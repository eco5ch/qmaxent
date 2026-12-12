"""Robustness tests for Harmonize with predictors that do not line up.

Every case builds small synthetic rasters whose cell values follow a
known smooth function of the ground position, harmonizes them, and then
checks the output against that function. A wrong grid, a shifted
raster, or cells filled with 0 show up as a large error.

Cases: different CRS, finer / coarser resolution, shifted origin,
partial overlap, no overlap, missing output folder, same file name in
two folders, output folder that holds the inputs, rasters without a
NoData value, NoData holes, categorical rasters.
"""

from __future__ import annotations

import os

import numpy as np
import pytest
import rasterio
from rasterio.crs import CRS
from rasterio.transform import from_origin
from rasterio.warp import transform as warp_transform

from bridge import raster_bridge as rb

UTM = CRS.from_epsg(32619)
UTM_NEXT_ZONE = CRS.from_epsg(32618)  # same area, grid rotated against UTM
GEO = CRS.from_epsg(4326)
X0, Y0 = 400000.0, 2100000.0  # upper-left corner of a 20 km x 20 km area
SIZE = 20000.0


def truth(x, y):
    return 100 + 0.004 * (x - X0) + 0.003 * (Y0 - y) + 20 * np.sin((x - X0) / 3000.0)


def classes(x, y):
    return np.floor((x - X0) / 5000.0) % 4 + 1


def _centres(transform, width, height, crs):
    cols, rows = np.meshgrid(np.arange(width) + 0.5, np.arange(height) + 0.5)
    xs, ys = transform * (cols, rows)
    if crs != UTM:
        ux, uy = warp_transform(crs, UTM, xs.ravel().tolist(), ys.ravel().tolist())
        xs = np.array(ux).reshape(cols.shape)
        ys = np.array(uy).reshape(cols.shape)
    return xs, ys


def make(
    path,
    crs=UTM,
    res=100.0,
    x0=X0,
    y0=Y0,
    width=200,
    height=200,
    dtype="float32",
    nodata=-9999.0,
    field=truth,
    hole=False,
):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    transform = from_origin(x0, y0, res, res)
    xs, ys = _centres(transform, width, height, crs)
    data = field(xs, ys).astype(dtype)
    if hole:
        data[10:30, 10:30] = nodata
    profile = dict(
        driver="GTiff",
        width=width,
        height=height,
        count=1,
        dtype=dtype,
        transform=transform,
        crs=crs,
    )
    if nodata is not None:
        profile["nodata"] = nodata
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(data, 1)
    return str(path)


def read(path, field=truth):
    """Return (values, valid mask, expected values) of a harmonized raster."""
    with rasterio.open(path) as src:
        data = src.read(1).astype("float64")
        nodata = src.nodata
        xs, ys = _centres(src.transform, src.width, src.height, src.crs)
    if nodata is None:
        valid = np.ones(data.shape, bool)
    elif np.isnan(nodata):
        valid = ~np.isnan(data)
    else:
        valid = data != nodata
    inside = (xs > X0) & (xs < X0 + SIZE) & (ys < Y0) & (ys > Y0 - SIZE)
    return data, valid, field(xs, ys), inside


def rmse(path):
    data, valid, expected, inside = read(path)
    m = valid & inside
    return float(np.sqrt(np.mean((data[m] - expected[m]) ** 2)))


def harmonize(paths, out_dir, cat=(), notes=None):
    new_paths, _ = rb.harmonize_rasters(
        paths, categorical_indices=list(cat), template_idx=0, output_dir=str(out_dir), notes=notes
    )
    assert rb.check_raster_consistency(new_paths)["is_consistent"]
    return new_paths


# --- grids that do not line up ------------------------------------------------


def test_different_crs(tmp_path):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(
            tmp_path / "in" / "geo.tif",
            crs=GEO,
            res=0.001,
            x0=-69.98,
            y0=19.02,
            width=260,
            height=260,
        ),
    ]
    assert not rb.check_raster_consistency(paths)["crs_uniform"]
    out = harmonize(paths, tmp_path / "out")
    assert rmse(out[1]) < 0.05


@pytest.mark.parametrize(
    "res,size,limit",
    [(25.0, 800, 0.05), (500.0, 40, 0.5)],
    ids=["finer", "coarser"],
)
def test_different_resolution(tmp_path, res, size, limit):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(tmp_path / "in" / "other.tif", res=res, width=size, height=size),
    ]
    assert not rb.check_raster_consistency(paths)["resolution_uniform"]
    out = harmonize(paths, tmp_path / "out")
    with rasterio.open(out[1]) as src:
        assert src.res == (100.0, 100.0)
    assert rmse(out[1]) < limit


def test_shifted_origin(tmp_path):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(tmp_path / "in" / "shift.tif", x0=X0 + 37, y0=Y0 - 37),
    ]
    assert not rb.check_raster_consistency(paths)["extent_uniform"]
    out = harmonize(paths, tmp_path / "out")
    # 37 m of a 100 m cell: without resampling onto the template grid the
    # error would be an order of magnitude larger.
    assert rmse(out[1]) < 0.1


def test_partial_overlap_is_clipped_to_common_area(tmp_path):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(tmp_path / "in" / "half.tif", x0=X0 + 8000, y0=Y0 - 6000),
    ]
    out = harmonize(paths, tmp_path / "out")
    with rasterio.open(out[0]) as src:
        assert (src.width, src.height) == (120, 140)
    # Same grid as the inputs: only float32 rounding remains.
    assert rmse(out[0]) < 1e-4 and rmse(out[1]) < 1e-4


def test_geographic_template_with_projected_raster(tmp_path):
    paths = [
        make(
            tmp_path / "in" / "geo.tif",
            crs=GEO,
            res=0.001,
            x0=-69.94,
            y0=18.98,
            width=150,
            height=150,
        ),
        make(tmp_path / "in" / "utm.tif"),
    ]
    out = harmonize(paths, tmp_path / "out")
    with rasterio.open(out[1]) as src:
        assert src.crs == GEO
    assert rmse(out[1]) < 0.1


# --- problems that are reported instead of producing wrong files ------------


def test_no_overlap_is_reported(tmp_path):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(tmp_path / "in" / "far.tif", x0=X0 + 50000),
    ]
    with pytest.raises(rb.RasterInputError, match="no spatial overlap"):
        rb.harmonize_rasters(paths, output_dir=str(tmp_path / "out"))


def test_output_folder_is_created(tmp_path):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(tmp_path / "in" / "shift.tif", x0=X0 + 37),
    ]
    out = harmonize(paths, tmp_path / "does" / "not" / "exist")
    assert all(os.path.isfile(p) for p in out)


def test_same_file_name_in_two_folders_gives_two_outputs(tmp_path):
    paths = [
        make(tmp_path / "a" / "bio1.tif"),
        make(tmp_path / "b" / "bio1.tif", res=50, width=400, height=400),
    ]
    out = harmonize(paths, tmp_path / "out")
    assert [os.path.basename(p) for p in out] == ["bio1.tif", "bio1_2.tif"]
    assert len(set(out)) == 2


def test_inputs_are_never_overwritten(tmp_path):
    folder = tmp_path / "in"
    paths = [
        make(folder / "template.tif"),
        make(folder / "shift.tif", x0=X0 + 37, y0=Y0 - 37),
    ]
    before = [open(p, "rb").read() for p in paths]
    with pytest.raises(rb.RasterInputError, match="overwrite the originals"):
        rb.harmonize_rasters(paths, output_dir=str(folder))
    assert [open(p, "rb").read() for p in paths] == before


# --- NoData ------------------------------------------------------------------


@pytest.mark.parametrize(
    "dtype,expected_nodata",
    [("float32", -9999.0), ("int16", -32768)],
)
def test_raster_without_nodata_gets_one_instead_of_zero_fill(tmp_path, dtype, expected_nodata):
    """A raster in another CRS does not fill the common bounding box. The
    cells outside its footprint used to be written as 0 and were then
    read as measurements."""
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(
            tmp_path / "in" / "rotated.tif",
            crs=UTM_NEXT_ZONE,
            x0=1028000,
            y0=2108000,
            width=230,
            height=230,
            dtype=dtype,
            nodata=None,
        ),
    ]
    notes = []
    out = harmonize(paths, tmp_path / "out", notes=notes)
    data, valid, _, _ = read(out[1])
    with rasterio.open(out[1]) as src:
        assert src.nodata == expected_nodata
    assert 0 < (~valid).sum() < 0.1 * valid.size  # the corners are NoData
    assert int(((data == 0) & valid).sum()) == 0  # and nothing is 0
    assert rmse(out[1]) < 1.0
    assert notes and notes[0]["kind"] == "nodata_assigned"
    assert notes[0]["nodata"] == expected_nodata


def test_integer_raster_using_its_full_range_is_written_as_float(tmp_path):
    path = tmp_path / "in" / "full.tif"
    os.makedirs(path.parent)
    data = np.resize(np.arange(256, dtype="uint8"), (100, 100))
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=100,
        height=100,
        count=1,
        dtype="uint8",
        crs=UTM,
        transform=from_origin(X0, Y0, 100, 100),
    ) as dst:
        dst.write(data, 1)
    with rasterio.open(path) as src:
        nodata, dtype, note = rb.choose_output_nodata(src)
    assert (nodata, dtype) == (-9999.0, "float32")
    assert "float32" in note


def test_nodata_hole_is_kept(tmp_path):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(tmp_path / "in" / "hole.tif", hole=True, x0=X0 + 37, y0=Y0 - 37),
    ]
    out = harmonize(paths, tmp_path / "out")
    _, valid, _, _ = read(out[1])
    assert 300 < (~valid).sum() < 600  # the 20 x 20 cell hole, resampled


# --- categorical -------------------------------------------------------------


def test_categorical_raster_keeps_its_class_codes(tmp_path):
    paths = [
        make(tmp_path / "in" / "template.tif"),
        make(
            tmp_path / "in" / "cls.tif",
            crs=GEO,
            res=0.001,
            x0=-69.98,
            y0=19.02,
            width=260,
            height=260,
            dtype="uint8",
            nodata=255,
            field=classes,
        ),
    ]
    out = harmonize(paths, tmp_path / "out", cat=(1,))
    data, valid, expected, inside = read(out[1], field=classes)
    assert set(np.unique(data[valid]).tolist()) <= {1.0, 2.0, 3.0, 4.0}
    m = valid & inside
    assert float((data[m] != expected[m]).mean()) < 0.01
