"""Bridge: QGIS raster layers ↔ rasterio file paths."""

import os
import tempfile

from qgis.core import (
    Qgis,
    QgsMessageLog,
    QgsRasterFileWriter,
    QgsRasterLayer,
    QgsRasterPipe,
)


def layer_to_path(layer: QgsRasterLayer) -> str:
    """Resolve a raster layer to a file path usable by rasterio.

    For file-backed layers the source path is returned directly.
    For in-memory or virtual layers a temporary GeoTIFF is written.

    Args:
        layer: A QGIS raster layer.

    Returns:
        Absolute file path to a GeoTIFF readable by rasterio.
    """
    source = layer.source()

    # File-backed layer: return path directly if it exists
    if os.path.isfile(source.split("|")[0]):
        return source.split("|")[0]

    # Memory / virtual layer: export to temp GeoTIFF
    QgsMessageLog.logMessage(
        f"Layer '{layer.name()}' is not file-backed; exporting to temp GeoTIFF",
        "QMaxent",
        Qgis.Info,
    )
    # Race-free temp filename via mkstemp; close the fd immediately so
    # QGIS's QgsRasterFileWriter can open the path for writing itself.
    fd, tmp = tempfile.mkstemp(suffix=".tif", prefix="qmaxent_ras_")
    os.close(fd)
    provider = layer.dataProvider()
    pipe = QgsRasterPipe()
    if not pipe.set(provider.clone()):
        raise RuntimeError(f"Cannot clone provider for layer '{layer.name()}'")

    writer = QgsRasterFileWriter(tmp)
    writer.setOutputFormat("GTiff")
    error = writer.writeRaster(
        pipe,
        provider.xSize(),
        provider.ySize(),
        provider.extent(),
        provider.crs(),
    )
    if error != QgsRasterFileWriter.NoError:
        raise RuntimeError(f"Failed to export raster layer '{layer.name()}'")

    return tmp


def layers_to_paths(layers: list) -> list:
    """Convert a list of QgsRasterLayer objects to file paths.

    Args:
        layers: List of QgsRasterLayer objects.

    Returns:
        List of file path strings.
    """
    return [layer_to_path(layer) for layer in layers]


def get_raster_crs(path: str):
    """Return a rasterio CRS for the raster at `path`, or None on failure.

    Used by the worker to verify CRS consistency between presence points
    and environmental rasters before training. Spatial cross-validation
    strategies (Geographic K-Fold, Buffered LOO) operate in the units of
    the presence-layer CRS, so a CRS mismatch silently corrupts those
    distance-based splits (Roberts et al. 2017).
    """
    import rasterio

    try:
        with rasterio.open(path) as src:
            return src.crs
    except Exception:
        return None


# ── Raster consistency check & harmonization ──────────────────────────────
#
# Maxent's mathematical formulation assumes that all environmental
# covariates are evaluated on the same spatial grid: same CRS, same
# extent, same resolution. When the input rasters do not share these
# properties, predictions are affected by silent reprojection errors,
# extrapolation outside the smallest common extent, and resolution-
# dependent variable importance distortions.
#
# Established SDM packages handle this in two ways: maxent.jar/dismo
# *require* the user to harmonize beforehand; biomod2 and SDMSelect
# expose explicit pre-harmonization helpers (e.g. SDMSelect's
# Prepare_r_multi). We follow the latter pattern, with rasterio.warp
# as the engine. Continuous rasters are resampled bilinearly; rasters
# that the user has tagged as categorical use nearest-neighbor
# resampling so that class labels are preserved (resampling a class
# raster with bilinear or cubic produces meaningless intermediate
# values like 2.7 between class 2 and class 3).


class RasterInputError(RuntimeError):
    """The rasters or the output folder cannot be used as given.

    Raised with a user-facing message (what is wrong, how to fix it).
    Workers show the message as is, without a Python traceback.
    """


class RasterCRSError(RasterInputError):
    """A raster's CRS cannot be used for reprojection."""


def _same_file(a: str, b: str) -> bool:
    try:
        return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))
    except OSError:
        return False


def plan_output_paths(raster_paths: list, output_dir: str) -> list:
    """Output file path for every input raster, in the same order.

    Two rules protect the user's data:
      * Inputs with the same file name in different folders (bio1.tif
        from two sources) get different output names (bio1.tif,
        bio1_2.tif). They used to be written to one file, so the second
        raster silently replaced the first and the model was fitted
        with the same layer twice. This only keeps the files apart:
        the dock gives the harmonized layers the names of the original
        layers, and refuses to start when two layers share a name.
      * An output never has the path of an input. Choosing the folder
        that holds the originals used to overwrite them.
    """
    used = set()
    out_paths = []
    for src_path in raster_paths:
        stem = os.path.splitext(os.path.basename(src_path))[0]
        name, k = stem, 2
        while name.lower() in used:
            name = f"{stem}_{k}"
            k += 1
        used.add(name.lower())
        # GeoTIFF regardless of the input driver.
        out_paths.append(os.path.join(output_dir, name + ".tif"))

    clashes = [
        os.path.basename(o) for o in out_paths if any(_same_file(o, i) for i in raster_paths)
    ]
    if clashes:
        raise RasterInputError(
            "The output folder contains the input rasters ("
            + ", ".join(clashes[:5])
            + ("…" if len(clashes) > 5 else "")
            + "). Writing there would overwrite the originals.\n\n"
            "Fix: choose a different (empty) output folder."
        )
    return out_paths


def choose_output_nodata(src):
    """NoData value and dtype for the harmonized copy of ``src``.

    A raster without a NoData value has no way to mark cells that fall
    outside its footprint after reprojection; GDAL writes 0 there, and
    0 is then read as a real measurement. So a NoData value is assigned:
      float rasters    -9999 (NaN if the data go down to -9999)
      integer rasters  the lowest value of a signed type / the highest
                       of an unsigned type when the data do not use it;
                       otherwise the copy is written as float32 with
                       -9999

    Returns ``(nodata, dtype, note)``; ``note`` is None when the raster
    already had a NoData value.
    """
    import numpy as np

    dtype = src.dtypes[0]
    if src.nodata is not None:
        return src.nodata, dtype, None

    dt = np.dtype(dtype)
    if dt.kind not in "fiu":
        return None, dtype, None

    lo, hi = None, None
    for band in range(1, src.count + 1):
        for _, window in src.block_windows(band):
            block = src.read(band, window=window)
            if block.size == 0:
                continue
            if dt.kind == "f":
                block = block[np.isfinite(block)]
                if block.size == 0:
                    continue
            bmin, bmax = block.min(), block.max()
            lo = bmin if lo is None else min(lo, bmin)
            hi = bmax if hi is None else max(hi, bmax)

    name = os.path.basename(src.name)
    if dt.kind == "f":
        nodata = -9999.0 if (lo is None or lo > -9999.0) else float("nan")
        return nodata, dtype, f"{name}: had no NoData value; {nodata} was assigned."
    info = np.iinfo(dt)
    candidate = info.min if dt.kind == "i" else info.max
    if lo is None or (lo > candidate if dt.kind == "i" else hi < candidate):
        return (
            int(candidate),
            dtype,
            f"{name}: had no NoData value; {int(candidate)} was assigned.",
        )
    return (
        -9999.0,
        "float32",
        f"{name}: had no NoData value and uses the full range of {dtype}; "
        f"written as float32 with NoData -9999.",
    )


def _suggest_epsg(name: str):
    """Return 'EPSG:xxxx' when an EPSG CRS has exactly this name."""
    if not name:
        return None
    try:
        from pyproj.database import query_crs_info

        hits = [i for i in query_crs_info(auth_name="EPSG") if i.name == name]
        if len(hits) == 1:
            return f"EPSG:{hits[0].code}"
    except Exception:
        pass
    return None


def describe_crs_problem(crs, bounds=None):
    """Return None when `crs` can be reprojected, else a short reason.

    Catches the two cases seen in practice with v0.1.7:
      * no CRS metadata at all, and
      * a CRS that PROJ reads as an Engineering / LOCAL_CS system with
        an "Unknown engineering datum". This happens when a .prj or
        GeoTIFF key set carries only a projection *name* (for example
        "NAD83(NSRS2007) / Michigan South") and no datum, so no
        transformation to any other CRS exists.
    """
    if crs is None:
        return "no coordinate reference system (CRS) is defined"
    try:
        from pyproj import CRS as _PCRS

        pc = _PCRS.from_wkt(crs.to_wkt())
        if pc.type_name.startswith("Engineering") or (
            not pc.is_projected and not pc.is_geographic and not pc.is_compound
        ):
            msg = (
                f'its CRS "{pc.name}" is a local (engineering) '
                f"system without a datum, so it cannot be reprojected"
            )
            epsg = _suggest_epsg(pc.name)
            if epsg:
                msg += f" (the name matches {epsg})"
            return msg
    except Exception:
        pass
    if bounds is not None:
        try:
            from rasterio.warp import transform_bounds

            transform_bounds(crs, "EPSG:4326", *bounds)
        except Exception as e:
            first = str(e).splitlines()[0][:160]
            return f"its CRS cannot be transformed to WGS 84 ({first})"
    return None


def _apply_crs_overrides(info: list, crs_overrides: dict = None):
    """Use a QGIS-assigned CRS for rasters whose file CRS is unusable.

    `crs_overrides` maps raster index -> CRS string (e.g. "EPSG:3592"),
    built from the QGIS layer CRS ("Set Layer CRS..."). It is only
    applied when the file's own CRS has a problem, so working rasters
    are never touched.
    """
    from rasterio.crs import CRS

    for i, r in enumerate(info):
        r["crs_override"] = False
        ov = (crs_overrides or {}).get(i)
        if ov and describe_crs_problem(r["crs"], r.get("bounds")):
            try:
                cand = CRS.from_user_input(ov)
                if not describe_crs_problem(cand, None):
                    r["crs"] = cand
                    r["crs_override"] = True
            except Exception:
                pass
    return info


def crs_problem_message(problems: list) -> str:
    """Build the user-facing text for a list of (path, reason)."""
    lines = ["These rasters cannot be aligned because of their coordinate reference system:"]
    for path, reason in problems:
        lines.append(f"  - {os.path.basename(path)}: {reason}.")
    lines.append("")
    lines.append(
        "How to fix: in the Layers panel, right-click the raster "
        "> Layer CRS > Set Layer CRS..., choose the correct CRS "
        "(e.g. the EPSG code shown above), then run the check "
        "again. Alternatively, re-export the raster with a "
        "complete .prj / GeoTIFF CRS (for example with "
        "Raster > Projections > Assign Projection)."
    )
    return "\n".join(lines)


def check_raster_consistency(raster_paths: list, crs_overrides: dict = None) -> dict:
    """Inspect a set of rasters and report whether they share a grid.

    Returns a dict with the following keys:
        crs_uniform        bool — all rasters share one CRS
        extent_uniform     bool — all rasters share bounding boxes (within a
                                  small numerical tolerance)
        resolution_uniform bool — all rasters share pixel sizes
        rasters            list of per-raster (path, crs, bounds, res) tuples
        is_consistent      bool — convenience: True iff all three uniform

    On read failure the returned dict has is_consistent=False and an
    'error' key describing the first failure.
    """
    import rasterio

    info = []
    try:
        for p in raster_paths:
            with rasterio.open(p) as src:
                info.append(
                    {
                        "path": p,
                        "crs": src.crs,
                        "bounds": tuple(src.bounds),
                        "res": tuple(src.res),
                    }
                )
    except Exception as e:
        return {
            "is_consistent": False,
            "error": f"Could not read raster: {e}",
            "crs_uniform": False,
            "extent_uniform": False,
            "resolution_uniform": False,
            "rasters": info,
        }

    if info:
        _apply_crs_overrides(info, crs_overrides)
        problems = []
        for r in info:
            reason = describe_crs_problem(r["crs"], r["bounds"])
            if reason:
                problems.append((r["path"], reason))
        if problems:
            return {
                "is_consistent": False,
                "error": crs_problem_message(problems),
                "crs_problems": problems,
                "crs_uniform": False,
                "extent_uniform": False,
                "resolution_uniform": False,
                "rasters": info,
            }

    if not info:
        return {
            "is_consistent": False,
            "error": "No rasters provided.",
            "crs_uniform": False,
            "extent_uniform": False,
            "resolution_uniform": False,
            "rasters": [],
        }

    # CRS comparison — use string form to side-step minor object differences
    crs_strings = {str(r["crs"]) if r["crs"] is not None else "" for r in info}
    crs_uniform = len(crs_strings) == 1 and "" not in crs_strings

    # Bounds: tolerance of 1e-6 in CRS units handles float roundoff
    def _bounds_close(a, b):
        return all(abs(x - y) < 1e-6 for x, y in zip(a, b))

    first_bounds = info[0]["bounds"]
    extent_uniform = all(_bounds_close(r["bounds"], first_bounds) for r in info)

    # Resolution: tolerance of 1e-9 of CRS units
    def _res_close(a, b):
        return all(abs(x - y) < 1e-9 for x, y in zip(a, b))

    first_res = info[0]["res"]
    resolution_uniform = all(_res_close(r["res"], first_res) for r in info)

    return {
        "is_consistent": crs_uniform and extent_uniform and resolution_uniform,
        "crs_uniform": crs_uniform,
        "extent_uniform": extent_uniform,
        "resolution_uniform": resolution_uniform,
        "rasters": info,
    }


def _intersection_bounds_in_crs(infos: list, target_crs):
    """Return the bounds (l, b, r, t) of the intersection of all rasters
    expressed in `target_crs`. Each raster's source bounds are
    transformed into target_crs first via rasterio.warp.transform_bounds
    so that an intersection is well-defined across heterogeneous CRSes.
    """
    from rasterio.warp import transform_bounds

    transformed = []
    for r in infos:
        if r["crs"] is None:
            # No CRS metadata; assume same as target (a common-but-fragile
            # convention for asc/grd files written without projection info).
            transformed.append(r["bounds"])
        else:
            try:
                transformed.append(transform_bounds(r["crs"], target_crs, *r["bounds"]))
            except Exception as e:
                reason = (
                    describe_crs_problem(r["crs"], r["bounds"])
                    or f"its CRS cannot be transformed to the "
                    f"template CRS ({str(e).splitlines()[0][:160]})"
                )
                raise RasterCRSError(crs_problem_message([(r["path"], reason)])) from e
    # Intersection: max of left/bottom, min of right/top
    lefts = [b[0] for b in transformed]
    bottoms = [b[1] for b in transformed]
    rights = [b[2] for b in transformed]
    tops = [b[3] for b in transformed]
    return (max(lefts), max(bottoms), min(rights), min(tops))


def harmonize_rasters(
    raster_paths: list,
    categorical_indices: list = None,
    template_idx: int = 0,
    output_dir: str = None,
    progress_callback=None,
    cancel_check=None,
    crs_overrides: dict = None,
    notes: list = None,
):
    """Reproject, resample, and clip every raster to a common grid.

    Produces a list of new raster paths whose CRS, resolution, and extent
    all match the *template* raster's grid (resolution + CRS) clipped to
    the intersection of the input rasters' extents. The intersection
    convention follows the standard SDM practice of training only where
    every covariate is defined (Hijmans 2024; SDMSelect Prepare_r_multi).

    Args:
        raster_paths: input raster file paths.
        categorical_indices: indices of rasters that should be resampled
            with nearest-neighbor instead of bilinear, to preserve class
            labels. None ↔ all continuous.
        template_idx: index of the raster whose CRS and pixel size define
            the output grid.
        output_dir: directory for harmonized copies. If None, a fresh
            temporary directory is created.
        progress_callback: optional callable(int, str) for percent and
            status messages, invoked once per raster.
        cancel_check: optional callable() -> bool. Polled at the start of
            each per-raster iteration; when it returns True the loop
            aborts cleanly and a RuntimeError("Cancelled") is raised.
            The harmonize worker passes a flag-checker here so the
            "Cancel" button on the modal progress dialog actually
            interrupts the work in progress.

        notes: optional list; things the user should see after a
            successful run are appended to it as dicts (``kind``,
            ``name``, ``text`` …), for example a NoData value that had
            to be assigned.

    Returns:
        Tuple (new_paths, output_dir). The caller is responsible for
        cleaning up output_dir when the workflow ends; the worker uses
        a try/finally for that.

    Raises:
        RasterInputError: a problem the user can fix (unusable CRS, no
            common area, output folder that would overwrite the inputs).
    """
    import os
    import tempfile

    import rasterio
    from rasterio.warp import (
        Resampling,
        reproject,
    )

    if not raster_paths:
        return [], None
    if output_dir is None:
        output_dir = tempfile.mkdtemp(prefix="qmaxent_harmonized_")
    os.makedirs(output_dir, exist_ok=True)
    # Decide every output path before anything is written, so a clash
    # with an input is reported while the originals are still intact.
    out_paths = plan_output_paths(raster_paths, output_dir)

    cat_set = set(categorical_indices or [])

    # 1. Read every raster's CRS / bounds and validate them up front, so
    #    an unusable CRS is reported by file name before any output is
    #    written (v0.1.8; v0.1.7 surfaced a raw PROJ JSON dump here).
    info = []
    for p in raster_paths:
        with rasterio.open(p) as src:
            info.append({"path": p, "crs": src.crs, "bounds": tuple(src.bounds), "res": src.res})
    _apply_crs_overrides(info, crs_overrides)
    problems = [(r["path"], describe_crs_problem(r["crs"], r["bounds"])) for r in info]
    problems = [(p, why) for p, why in problems if why]
    if problems:
        raise RasterCRSError(crs_problem_message(problems))

    target_crs = info[template_idx]["crs"]
    target_res = info[template_idx]["res"]

    # 2. Compute intersection extent in target CRS.
    bounds = _intersection_bounds_in_crs(info, target_crs)
    if bounds[2] <= bounds[0] or bounds[3] <= bounds[1]:
        raise RasterInputError(
            f"Rasters have no spatial overlap in the template CRS "
            f"({target_crs}); harmonization aborted. Check that input "
            f"rasters cover a common region."
        )

    # 3. Compute the destination transform on the template's grid, snapped
    #    to the intersection bounds. We use calculate_default_transform
    #    twice — first to obtain a snapped origin from the template,
    #    then we manually clip to the intersection by adjusting the
    #    transform and dimensions.
    from rasterio.transform import from_origin

    px_w, px_h = target_res
    # Snap intersection origin to the template's pixel grid so output
    # rasters are pixel-aligned to the template (the -tap behavior of
    # gdalwarp). We anchor on the template's upper-left and walk in
    # whole-pixel increments.
    # Template bounds in target_crs (target_crs IS the template's CRS,
    # possibly a QGIS override, so this is a no-op transform).
    tmpl_l, tmpl_b, tmpl_r, tmpl_t = info[template_idx]["bounds"]
    # Find the smallest-step pixel snap from the template's upper-left
    snap_x = tmpl_l + round((bounds[0] - tmpl_l) / px_w) * px_w
    snap_y = tmpl_t - round((tmpl_t - bounds[3]) / px_h) * px_h
    width = max(1, int(round((bounds[2] - snap_x) / px_w)))
    height = max(1, int(round((snap_y - bounds[1]) / px_h)))
    dst_transform = from_origin(snap_x, snap_y, px_w, px_h)

    # 4. Reproject every raster to this destination grid.
    new_paths = []
    n = len(raster_paths)
    for i, src_path in enumerate(raster_paths):
        # Honour user cancel before doing any work for this raster.
        # Outputs already written to output_dir are left in place; the
        # caller (HarmonizeWorker) removes the directory on cancel.
        if cancel_check is not None and cancel_check():
            raise RuntimeError("Cancelled")
        if progress_callback:
            progress_callback(
                int(((i) / n) * 100),
                f"Harmonizing {os.path.basename(src_path)} ({i + 1}/{n})",
            )
        out_path = out_paths[i]

        resampling = Resampling.nearest if i in cat_set else Resampling.bilinear

        with rasterio.open(src_path) as src:
            # Cells outside the source footprint must be NoData, never 0
            # (see choose_output_nodata).
            out_nodata, out_dtype, note = choose_output_nodata(src)
            if note:
                QgsMessageLog.logMessage(note, "QMaxent", Qgis.Info)
                if notes is not None:
                    # Structured, so the dialog can show it in the UI language.
                    notes.append(
                        {
                            "kind": "nodata_assigned",
                            "name": os.path.basename(src_path),
                            "nodata": out_nodata,
                            "as_float": out_dtype != src.dtypes[0],
                            "text": note,
                        }
                    )
            profile = src.profile.copy()
            profile.update(
                {
                    "driver": "GTiff",
                    "crs": target_crs,
                    "transform": dst_transform,
                    "width": width,
                    "height": height,
                    "compress": "lzw",
                    "dtype": out_dtype,
                }
            )
            if out_nodata is not None:
                profile["nodata"] = out_nodata

            with rasterio.open(out_path, "w", **profile) as dst:
                for band_idx in range(1, src.count + 1):
                    if info[i].get("crs_override"):
                        # A band object carries the file's own (unusable)
                        # CRS, which reproject() would use; pass arrays so
                        # the QGIS-assigned CRS is honoured.
                        import numpy as _np

                        nod = profile.get("nodata")
                        out_arr = _np.full(
                            (height, width),
                            nod if nod is not None else 0,
                            dtype=profile["dtype"],
                        )
                        reproject(
                            source=src.read(band_idx),
                            destination=out_arr,
                            src_transform=src.transform,
                            src_crs=info[i]["crs"],
                            src_nodata=src.nodata,
                            dst_transform=dst_transform,
                            dst_crs=target_crs,
                            dst_nodata=nod,
                            resampling=resampling,
                        )
                        dst.write(out_arr, band_idx)
                    else:
                        reproject(
                            source=rasterio.band(src, band_idx),
                            destination=rasterio.band(dst, band_idx),
                            src_transform=src.transform,
                            src_crs=src.crs,
                            src_nodata=src.nodata,
                            dst_transform=dst_transform,
                            dst_crs=target_crs,
                            dst_nodata=out_nodata,
                            resampling=resampling,
                        )
                    # Carry over the GDAL "thematic" hint and category
                    # names so QMaxent's categorical detector still
                    # recognises the harmonized copy.
                    if i in cat_set:
                        dst.update_tags(LAYER_TYPE="thematic")
                        try:
                            names = src.tags(band_idx).get("CATEGORY_NAMES")
                            if names:
                                dst.update_tags(band_idx, CATEGORY_NAMES=names)
                        except Exception:
                            pass
        new_paths.append(out_path)

    if progress_callback:
        progress_callback(100, "Harmonization complete")

    return new_paths, output_dir


def load_raster_to_qgis(path: str, name: str, transform: str = "cloglog"):
    """Load a suitability raster and apply a green-to-red colour ramp.

    Args:
        path: Path to the GeoTIFF file.
        name: Display name for the layer.
        transform: Maxent transform used ('cloglog', 'logistic', or 'raw').
                   cloglog/logistic outputs are bounded [0, 1] so we use a
                   fixed range; raw uses actual raster statistics.

    Returns:
        QgsRasterLayer added to the current project.
    """
    from qgis.core import (
        QgsColorRampShader,
        QgsProject,
        QgsRasterBandStats,
        QgsRasterLayer,
        QgsRasterShader,
        QgsSingleBandPseudoColorRenderer,
    )
    from qgis.PyQt.QtGui import QColor

    layer = QgsRasterLayer(path, name)
    if not layer.isValid():
        raise RuntimeError(f"Output raster is not valid: {path}")

    # Add to project FIRST so QGIS finishes initialisation before we
    # set a custom renderer (otherwise QGIS resets it on first render).
    QgsProject.instance().addMapLayer(layer)

    # ── Value range ───────────────────────────────────────────────────────
    if transform in ("cloglog", "logistic"):
        vmin, vmax = 0.0, 1.0
    else:
        stats = layer.dataProvider().bandStatistics(
            1,
            QgsRasterBandStats.Min | QgsRasterBandStats.Max,
        )
        vmin = stats.minimumValue
        vmax = stats.maximumValue
        if vmax <= vmin:
            vmin, vmax = 0.0, 1.0

    # ── GnBu colour ramp (elapid default) ────────────────────────────────
    # ColorBrewer's GnBu (Green→Blue) sequential ramp — the colormap
    # elapid uses by default for its prediction outputs. Switching to
    # match elapid's convention keeps QMaxent's QGIS rendering visually
    # consistent with the matplotlib previews researchers see when
    # using elapid directly. Like viridis, GnBu is perceptually
    # ordered (lightness increases monotonically toward high values)
    # and color-blind friendly. 7 stops sampled evenly from
    # matplotlib's GnBu_r-equivalent so QGIS reproduces the same
    # gradient without depending on an optional cpt-city ramp.
    gnbu_stops = [
        (0.00, QColor(247, 252, 240)),  # palest green
        (0.17, QColor(224, 243, 219)),
        (0.33, QColor(204, 235, 197)),
        (0.50, QColor(168, 221, 181)),
        (0.67, QColor(123, 204, 196)),
        (0.83, QColor(67, 162, 202)),
        (1.00, QColor(8, 64, 129)),  # deepest blue
    ]
    span = vmax - vmin
    ramp_items = [
        QgsColorRampShader.ColorRampItem(vmin + t * span, color, f"{vmin + t * span:.3f}")
        for t, color in gnbu_stops
    ]
    color_ramp = QgsColorRampShader()
    color_ramp.setColorRampType(QgsColorRampShader.Interpolated)
    color_ramp.setColorRampItemList(ramp_items)
    color_ramp.setMinimumValue(vmin)
    color_ramp.setMaximumValue(vmax)

    shader = QgsRasterShader()
    shader.setMinimumValue(vmin)
    shader.setMaximumValue(vmax)
    shader.setRasterShaderFunction(color_ramp)

    renderer = QgsSingleBandPseudoColorRenderer(layer.dataProvider(), 1, shader)
    renderer.setClassificationMin(vmin)
    renderer.setClassificationMax(vmax)
    # NOTE: QgsSingleBandPseudoColorRenderer does NOT have setContrastEnhancement.
    # That method belongs to QgsSingleBandGrayRenderer only.
    # The classification range above fully controls the colour mapping.

    layer.setRenderer(renderer)
    layer.triggerRepaint()
    return layer


# ── Categorical detection ──────────────────────────────────────────────────
#
# Following the convention of dismo, ENMeval, SDMtune, and maxent.jar, the
# user — not the plugin — declares which rasters are categorical. This
# helper reads ONLY explicit metadata hints (GDAL RAT thematic type,
# LAYER_TYPE='thematic', explicit color tables, GDAL category names); it
# never infers categorical status from data type or unique-value counts
# because those signals produce false positives on rasters like elevation
# that are stored as integers but are continuous.
def detect_categorical_hint(path: str) -> bool:
    """Return True if the GeoTIFF metadata explicitly declares the raster
    as categorical/thematic.

    Detection rules (all conservative — explicit declarations only):

    1. GDAL Raster Attribute Table (RAT) of thematic type. This is the
       official GDAL standard for categorical rasters and is what R's
       ``gdalraster`` package writes via ``setDefaultRAT(table_type =
       "thematic")``. See https://gdal.org for ``GDALRATTableType`` and
       ``GRTT_THEMATIC``.
    2. GDAL metadata key ``LAYER_TYPE='thematic'`` (ESRI/ArcGIS
       convention; widely recognised though not strictly part of the
       GDAL spec).
    3. The first band exposes non-empty ``CATEGORY_NAMES`` (GDAL
       standard ``GetCategoryNames``).
    4. The first band has an attached colour table that is paletted
       (``ColorInterp.palette``).

    Returns False on any I/O error; the caller then leaves the raster
    flagged as continuous, which is the safe default.
    """
    try:
        import rasterio
        from rasterio.enums import ColorInterp

        with rasterio.open(path) as src:
            # Rule 1: GDAL RAT thematic — the official categorical standard.
            # rasterio doesn't expose RAT directly so we drop to the GDAL
            # dataset handle. This is a no-op on drivers that don't carry
            # RAT (e.g. plain GeoTIFFs without one).
            try:
                from osgeo import gdal as _gdal  # noqa: F401

                ds = _gdal.Open(path)
                if ds is not None:
                    band = ds.GetRasterBand(1)
                    if band is not None:
                        rat = band.GetDefaultRAT()
                        if rat is not None:
                            # GRTT_THEMATIC == 0 ; GRTT_ATHEMATIC == 1
                            try:
                                if rat.GetTableType() == _gdal.GRTT_THEMATIC:
                                    return True
                            except Exception:
                                pass
            except ImportError:
                # osgeo.gdal is normally available wherever rasterio is,
                # but we tolerate its absence and fall through to the
                # other detection rules below.
                pass

            # Rule 2: LAYER_TYPE='thematic' (ESRI/ArcGIS convention)
            tags = {k.lower(): v for k, v in (src.tags() or {}).items()}
            if str(tags.get("layer_type", "")).strip().lower() == "thematic":
                return True
            band_tags = {k.lower(): v for k, v in (src.tags(1) or {}).items()}
            if str(band_tags.get("layer_type", "")).strip().lower() == "thematic":
                return True

            # Rule 3: GDAL category names on band 1
            if band_tags.get("category_names"):
                return True

            # Rule 4: paletted color interpretation
            try:
                if src.colorinterp[0] == ColorInterp.palette:
                    return True
            except Exception:
                pass
    except Exception as e:
        QgsMessageLog.logMessage(f"detect_categorical_hint: {e}", "QMaxent", Qgis.Warning)
        return False
    return False
