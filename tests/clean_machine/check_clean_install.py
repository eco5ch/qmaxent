"""End-to-end check on a machine that has QGIS and nothing else.

Run with the Python that ships with QGIS (Windows:
``"C:\\Program Files\\QGIS 3.xx\\bin\\python-qgis.bat" check_clean_install.py``;
Linux: ``python3 check_clean_install.py``; macOS: the ``python`` inside
``QGIS.app/Contents/MacOS``). No QGIS window is opened.

Steps
1. Install QMaxent's dependencies with the plugin's own installer into
   an empty folder.
2. Import every package inside this one process, the way a running
   QGIS does, and record where each one comes from. NumPy must be the
   copy QGIS ships.
3. Download the Bradypus example and train a default model with the
   plugin's own worker. The AUC values must match the reference run.

Exit code 0 means every step passed.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import re
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# Reference values of the default Bradypus run (seed 42, 10,000
# background points, Geographic K-Fold with 5 folds).
REF_TRAIN_AUC = 0.9135
REF_CV_AUC = 0.7524
TOLERANCE = 0.002

BRADYPUS_URL = "https://raw.githubusercontent.com/cran/dismo/master/inst/ex"
RASTERS = ["bio12", "bio16", "bio17", "bio1", "bio5", "bio6", "bio7", "bio8", "biome"]

lines = []


def say(text=""):
    print(text, flush=True)
    lines.append(text)


def fail(text):
    say(f"FAILED: {text}")
    write_summary()
    sys.exit(1)


def write_summary():
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("```\n" + "\n".join(lines) + "\n```\n")


def load_plugin():
    spec = importlib.util.spec_from_file_location(
        "qmaxent", os.path.join(ROOT, "__init__.py"), submodule_search_locations=[ROOT]
    )
    pkg = importlib.util.module_from_spec(spec)
    sys.modules["qmaxent"] = pkg
    spec.loader.exec_module(pkg)
    return pkg


def main():
    cache = os.environ.get("QMAXENT_CACHE_DIR") or tempfile.mkdtemp(prefix="qmaxent_cache_")
    os.environ["QMAXENT_CACHE_DIR"] = cache
    if os.path.isdir(cache) and os.listdir(cache):
        fail(f"the package folder is not empty: {cache}")

    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from qgis.core import Qgis, QgsApplication

    app = QgsApplication([], False)
    app.initQgis()
    import numpy

    say(f"QGIS {Qgis.QGIS_VERSION} | Python {sys.version.split()[0]} | {sys.platform}")
    say(f"NumPy shipped with QGIS: {numpy.__version__}")

    pkg = load_plugin()
    vm = importlib.import_module("qmaxent.core.venv_manager")
    say(f"QMaxent {pkg.__version__} | package folder: {vm.VENV_DIR}")

    # 1. install
    t0 = time.time()
    ok, msg = vm.create_venv_and_install(progress_callback=lambda p, m: None)
    say(f"1. install: ok={ok} ({time.time() - t0:.0f} s) {msg}")
    if not ok:
        fail("dependency installation")
    info = vm.describe_dependencies()
    say("   used from QGIS: " + ", ".join(f"{n} {v}" for n, v in info["reuse"].items()))
    say("   installed by QMaxent: " + ", ".join(info["install"]))

    # 2. imports inside this process
    state, detail = vm.check_runtime(force=True)
    say(f"2. in-process check: {state} {detail}")
    if state != vm.RUNTIME_OK:
        fail("in-process import check")
    own = os.path.normcase(os.path.abspath(cache))
    for name in [
        "numpy",
        "scipy",
        "pandas",
        "pyproj",
        "shapely",
        "geopandas",
        "matplotlib",
        "rasterio",
        "sklearn",
        "rtree",
        "tqdm",
        "openpyxl",
        "elapid",
    ]:
        mod = importlib.import_module(name)
        where = os.path.normcase(os.path.abspath(getattr(mod, "__file__", "") or ""))
        src = "QMaxent" if where.startswith(own) else "QGIS"
        say(f"   {name:11s} {getattr(mod, '__version__', ''):10s} {src}")
        if name == "numpy" and src != "QGIS":
            fail("numpy was installed a second time")

    # 3. train on Bradypus
    import geopandas as gpd
    import pandas as pd

    data = tempfile.mkdtemp(prefix="bradypus_")
    files = ["bradypus.csv"] + [f"{n}.{ext}" for n in RASTERS for ext in ("grd", "gri")]
    for f in files:
        urllib.request.urlretrieve(f"{BRADYPUS_URL}/{f}", os.path.join(data, f))
    csv = pd.read_csv(os.path.join(data, "bradypus.csv"))
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(csv["lon"], csv["lat"]), crs="EPSG:4326")

    mw = importlib.import_module("qmaxent.workers.maxent_worker")
    out = tempfile.mkdtemp(prefix="qmaxent_out_")
    cfg = dict(
        presence_gdf=pts,
        raster_paths=[os.path.join(data, f"{n}.grd") for n in RASTERS],
        feature_names=RASTERS,
        categorical_indices=[RASTERS.index("biome")],
        n_background=10000,
        feature_types_auto=True,
        feature_types=[],
        beta_mult=1.0,
        transform="cloglog",
        n_hinge=50,
        n_threshold=50,
        add_to_bg=True,
        distance_weights=False,
        cv_method=1,
        n_folds=5,
        grid_size=50000.0,
        buffer_dist=50000,
        random_seed=42,
        do_jackknife=False,
        do_permutation=False,
        permutation_repeats=10,
        permutation_eval="train",
        output_model=os.path.join(out, "model.pkl"),
        output_xlsx=None,
    )
    worker = mw.MaxentWorker(cfg)
    log = []
    worker.log.connect(log.append)
    t0 = time.time()
    worker._execute()
    text = "\n".join(log)
    m_train = re.search(r"Training AUC = ([0-9.]+)", text)
    m_cv = re.search(r"CV AUC[^=]*= ([0-9.]+)", text)
    m_n = re.search(r"Presence: ([0-9,]+), Background: ([0-9,]+)", text)
    if not (m_train and m_cv):
        say(text[-1500:])
        fail("training did not report AUC values")
    train_auc, cv_auc = float(m_train.group(1)), float(m_cv.group(1))
    say(
        f"3. training ({time.time() - t0:.0f} s): presences {m_n.group(1) if m_n else '?'}, "
        f"background {m_n.group(2) if m_n else '?'}, "
        f"training AUC {train_auc:.4f} (reference {REF_TRAIN_AUC}), "
        f"CV AUC {cv_auc:.4f} (reference {REF_CV_AUC})"
    )
    if abs(train_auc - REF_TRAIN_AUC) > TOLERANCE or abs(cv_auc - REF_CV_AUC) > TOLERANCE:
        fail("AUC values differ from the reference run")
    if not os.path.isfile(cfg["output_model"]):
        fail("the model file was not written")

    say("ALL STEPS PASSED")
    write_summary()


if __name__ == "__main__":
    main()
