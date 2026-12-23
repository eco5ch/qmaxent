"""Run only via the isolated GeoAI Python; do not import QGIS here."""

import json
import math
import os
import sys
from importlib.metadata import version
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
import torch
from deepforest import main as forest
from omniwatermask import make_water_mask
from rasterio.enums import ColorInterp
from shapely.geometry import Polygon

TREE_REPO = "weecology/deepforest-tree"
TREE_REV = "cc21436bc5d572dde8ff5f93c1e71a32f563cace"
MAX_PIXELS = 16_000_000


def progress(pct, message):
    print(f"QMAXENT_PROGRESS {pct} {message}", flush=True)


def inspect(src, config):
    if not src.crs or src.transform.is_identity:
        raise ValueError("Input must be a georeferenced GeoTIFF with a CRS.")
    if src.width * src.height > MAX_PIXELS:
        raise ValueError("First release limit: 16 million pixels. Clip a smaller test area first.")
    if any(not 1 <= b <= src.count for b in config["bands"]):
        raise ValueError("Selected band numbers do not exist in this image.")
    if config["model"] == "deepforest":
        if any(src.dtypes[b - 1] != "uint8" for b in config["bands"]):
            raise ValueError("DeepForest requires an 8-bit RGB orthophoto in this version.")
        if min(src.width, src.height) < 64:
            raise ValueError("DeepForest needs an image at least 64 x 64 pixels.")
        if (
            not src.crs.is_projected
            or src.crs.linear_units_factor[1]
            * max(
                math.hypot(src.transform.a, src.transform.d),
                math.hypot(src.transform.b, src.transform.e),
            )
            > 1
        ):
            raise ValueError("Use a projected RGB orthophoto with pixel size no greater than 1 m.")


def water(config, work, models):
    device = config.get("device", "cpu")
    if device == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable. Check the NVIDIA driver or select CPU.")
    patch = config.get("inference_patch_size", 1000)
    overlap = config.get("inference_overlap_size", 300)
    if not 0 <= overlap < patch:
        raise ValueError("Overlap must be smaller than patch size.")
    nodata = config.get("no_data_value", 0)
    progress(15, "OmniWaterMask: loading weights and obtaining water reference data…")
    paths = make_water_mask(
        scene_paths=[Path(config["input"])],
        band_order=config["bands"],
        inference_device=device,
        inference_patch_size=patch,
        inference_overlap_size=overlap,
        no_data_value=nodata,
        mosaic_device="cpu",
        batch_size=1,
        output_dir=work,
        cache_dir=models / "owm-vectors",
        destination_model_dir=models / "omniwatermask",
        overwrite=config.get("overwrite", True),
    )
    if not paths or len(paths) != 1:
        raise RuntimeError(
            "OmniWaterMask produced no result. Check the network and the input image."
        )
    progress(90, "Validating water mask and preserving source NoData…")
    with rasterio.open(config["input"]) as src, rasterio.open(paths[0]) as mask:
        if (
            mask.crs != src.crs
            or not mask.transform.almost_equals(src.transform)
            or mask.shape != src.shape
            or mask.count != 1
        ):
            raise RuntimeError("Water mask is not aligned to the source grid.")
        values = mask.read(1)
        valid = (src.dataset_mask() != 0) & np.isin(values, [0, 1])
        missing = np.ones(src.shape, dtype=bool)
        for band in config["bands"]:
            missing &= src.read(band) == nodata
        valid &= ~missing
        # Zero is a valid non-water class, not NoData.
        if mask.nodata not in (0, 1):
            valid &= mask.read_masks(1) != 0
        if not valid.any():
            raise RuntimeError("No valid water-mask pixels were returned.")
        profile = dict(
            driver="GTiff",
            count=1,
            dtype="uint8",
            nodata=255,
            width=src.width,
            height=src.height,
            transform=src.transform,
            crs=src.crs,
            compress="deflate",
        )
        with rasterio.open(work / "output.tif", "w", **profile) as out:
            out.write(np.where(valid, values, 255).astype("uint8"), 1)
            out.update_tags(
                model="OmniWaterMask",
                package_version=version("omniwatermask"),
                vector_source="overture",
                input_bands=json.dumps(config["bands"]),
            )
    return dict(
        package_version=version("omniwatermask"), water_pixels=int(((values == 1) & valid).sum())
    )


def trees(config, work):
    rgb = work / "rgb.tif"
    with rasterio.open(config["input"]) as src:
        crs, transform, width, height = src.crs, src.transform, src.width, src.height
        valid = src.dataset_mask() != 0
        pixels = src.read(config["bands"])
        pixels[:, ~valid] = 0
        with rasterio.open(
            rgb,
            "w",
            driver="GTiff",
            count=3,
            dtype="uint8",
            width=width,
            height=height,
            transform=transform,
            crs=crs,
        ) as out:
            out.write(pixels)
            out.colorinterp = (ColorInterp.red, ColorInterp.green, ColorInterp.blue)
    progress(25, "DeepForest: preparing pretrained tree crown weights…")
    model = forest.deepforest(
        config_args={
            "model": {"name": TREE_REPO, "revision": TREE_REV},
            "accelerator": "cpu",
            "devices": 1,
            "workers": 0,
            "log_root": str(work / "logs"),
        }
    )
    progress(45, "DeepForest: detecting tree crowns in overlapping patches…")
    rows = model.predict_tile(path=str(rgb), patch_size=min(400, width, height), patch_overlap=0.25)
    geometries, scores, labels = [], [], []
    if rows is not None:
        for row in rows.itertuples(index=False):
            score = float(row.score)
            if not math.isfinite(score) or score < config["score"]:
                continue
            x0, x1 = max(0, row.xmin), min(width, row.xmax)
            y0, y1 = max(0, row.ymin), min(height, row.ymax)
            if not (x0 < x1 and y0 < y1 and valid[int((y0 + y1) / 2), int((x0 + x1) / 2)]):
                continue
            geometries.append(
                Polygon([transform * point for point in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
            )
            scores.append(score)
            labels.append(str(row.label))
    progress(90, "Saving georeferenced crown detection boxes…")
    frame = gpd.GeoDataFrame(
        {
            "score": np.asarray(scores, dtype=float),
            "label": np.asarray(labels, dtype=str),
            "revision": [TREE_REV] * len(scores),
        },
        geometry=geometries,
        crs=crs.to_wkt(),
    )
    frame.to_file(
        work / "output.gpkg",
        layer="crowns",
        driver="GPKG",
        engine="pyogrio",
        index=False,
        geometry_type="Polygon",
    )
    return dict(
        package_version=version("deepforest"), model_revision=TREE_REV, detections=len(scores)
    )


def main():
    if sys.argv[1:] in (["--check"], ["--check-cuda"]):
        if sys.argv[1] == "--check-cuda":
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA unavailable. Check your NVIDIA driver.")
            torch.ones(1, device="cuda").sum().item()
        else:
            assert torch.version.cuda is None, "Expected CPU-only PyTorch"
        assert callable(make_water_mask) and callable(forest.deepforest.predict_tile)
        print(
            f"GeoAI ready: torch {torch.__version__}, OmniWaterMask {version('omniwatermask')}, DeepForest {version('deepforest')}",
            flush=True,
        )
        return
    request, work, models = map(Path, sys.argv[1:])
    config = json.loads(request.read_text(encoding="utf-8"))
    torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
    models.mkdir(parents=True, exist_ok=True)
    progress(5, "Checking image projection, bands and size…")
    with rasterio.open(config["input"]) as src:
        inspect(src, config)
    result = (
        water(config, work, models) if config["model"] == "omniwatermask" else trees(config, work)
    )
    (work / "result.json").write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    main()
