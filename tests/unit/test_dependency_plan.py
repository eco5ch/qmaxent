"""Unit tests for the "reuse what QGIS ships" dependency plan.

A QGIS process holds one copy of each package and loads its own numpy
before any plugin runs, so QMaxent must not install a second numpy /
scipy / pandas next to the ones QGIS provides. These tests pin that
rule for the two package sets found in QGIS 3.44 Windows installers.
"""

from __future__ import annotations

import json

from core import venv_manager as vm

# Versions read from the QGIS 3.44.3 and 3.44.15 standalone installers.
QGIS_3_44_3 = {
    "numpy": "1.26.4",
    "scipy": "1.13.0",
    "pandas": "2.3.1",
    "pyproj": "3.7.0",
    "matplotlib": "3.10.0",
    "geopandas": "1.0.1",
    "openpyxl": "3.1.2",
}
QGIS_3_44_15 = {
    "numpy": "2.4.6",
    "scipy": "1.18.1",
    "pandas": "3.0.6",
    "pyproj": "3.8.0",
    "matplotlib": "3.11.2",
    "geopandas": "1.1.4",
    "openpyxl": "3.1.5",
}
MISSING_IN_QGIS = {"scikit-learn", "rasterio", "rtree", "tqdm", "elapid", "earthengine-api"}


def test_norm_name():
    assert vm._norm_name("scikit_learn") == "scikit-learn"
    assert vm._norm_name("Pillow") == "pillow"


def test_bundled_packages_are_reused_not_installed():
    for bundled in (QGIS_3_44_3, QGIS_3_44_15):
        reuse, install, problems = vm.plan_requirements(bundled)
        assert not problems
        assert reuse == bundled
        assert {n for n, _ in install} == MISSING_IN_QGIS


def test_compatible_earth_engine_client_is_reused():
    bundled = {**QGIS_3_44_15, "earthengine-api": "1.5.0"}
    reuse, install, problems = vm.plan_requirements(bundled)
    assert not problems
    assert reuse == bundled
    assert {name for name, _ in install} == MISSING_IN_QGIS - {"earthengine-api"}


def test_numpy_is_never_installed_next_to_qgis_numpy():
    reuse, install, problems = vm.plan_requirements({"numpy": "1.21.0"})
    assert "numpy" not in {n for n, _ in install}
    assert problems and "numpy" in problems[0]


def test_other_bundled_package_out_of_range_is_installed():
    bundled = dict(QGIS_3_44_15, pandas="1.5.3")
    reuse, install, problems = vm.plan_requirements(bundled)
    assert not problems
    assert "pandas" in {n for n, _ in install}
    assert "pandas" not in reuse


def test_engine_is_pinned_and_installed_without_deps():
    spec = dict(vm.REQUIRED_PACKAGES)["elapid"]
    assert spec.startswith("==")
    assert "elapid" in vm.NO_DEPS_PACKAGES


def test_pins_from_report_skip_what_qgis_provides(tmp_path):
    report = {
        "install": [
            {"metadata": {"name": "numpy", "version": "2.4.6"}},
            {"metadata": {"name": "scikit-learn", "version": "1.5.2"}},
            {"metadata": {"name": "joblib", "version": "1.6.0"}},
        ]
    }
    p = tmp_path / "report.json"
    p.write_text(json.dumps(report), encoding="utf-8")
    pins = vm._pins_from_report(str(p), QGIS_3_44_15)
    assert pins == ["joblib==1.6.0", "scikit-learn==1.5.2"]


def test_env_folder_is_keyed_by_numpy_line(monkeypatch):
    monkeypatch.setattr(vm, "get_bundled_packages", lambda paths=None: dict(QGIS_3_44_3))
    assert vm._env_dir_name().endswith("_np1.26")
    monkeypatch.setattr(vm, "get_bundled_packages", lambda paths=None: dict(QGIS_3_44_15))
    assert vm._env_dir_name().endswith("_np2.4")


def test_orphaned_submodules_are_dropped_after_failed_import():
    import sys
    import types

    sys.modules["qmx_fake_pkg.sub"] = types.ModuleType("qmx_fake_pkg.sub")
    vm._drop_orphaned_submodules("qmx_fake_pkg")
    assert "qmx_fake_pkg.sub" not in sys.modules


def test_module_loaded_from_another_qmaxent_folder_is_stale(tmp_path, monkeypatch):
    import sys
    import types

    monkeypatch.setattr(vm, "CACHE_DIR", str(tmp_path))
    current = tmp_path / "env_py3.12_np2.4" / "Lib" / "site-packages"
    old = tmp_path / "venv_py3.12" / "Lib" / "site-packages" / "qmx_old_pkg"
    old.mkdir(parents=True)
    current.mkdir(parents=True)
    mod = types.ModuleType("qmx_old_pkg")
    mod.__file__ = str(old / "__init__.py")
    monkeypatch.setitem(sys.modules, "qmx_old_pkg", mod)
    assert vm._stale_loaded_modules(str(current)) == ["qmx_old_pkg"]


def test_legacy_folder_detection_and_removal(tmp_path, monkeypatch):
    monkeypatch.setattr(vm, "_use_target_mode", lambda: True)
    monkeypatch.setattr(vm, "CACHE_DIR", str(tmp_path))
    current = tmp_path / "env_py3.12_np2.4"
    other_qgis = tmp_path / "env_py3.12_np1.26"
    legacy = tmp_path / "venv_py3.12"
    for d in (current, other_qgis, legacy):
        (d / "Lib" / "site-packages").mkdir(parents=True)
    monkeypatch.setattr(vm, "VENV_DIR", str(current))

    assert vm.find_legacy_folders() == [str(legacy)]
    removed, failed = vm.remove_legacy_folders()
    assert removed == [str(legacy)] and not failed
    # The folder in use and the folder of another QGIS install stay.
    assert current.is_dir() and other_qgis.is_dir()
    assert vm.find_legacy_folders() == []


def test_legacy_folder_is_reported_on_linux_and_macos_too(tmp_path, monkeypatch):
    # Linux / macOS also moved from ``venv_pyX.Y`` to ``env_pyX.Y_np…``.
    monkeypatch.setattr(vm, "_use_target_mode", lambda: False)
    monkeypatch.setattr(vm, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(vm, "VENV_DIR", str(tmp_path / "env_py3.12_np1.26"))
    (tmp_path / "venv_py3.12").mkdir()
    assert vm.find_legacy_folders() == [str(tmp_path / "venv_py3.12")]


# Versions of the Ubuntu 24.04 system packages that a QGIS Python sees.
UBUNTU_24_04 = {
    "numpy": "1.26.4",
    "scipy": "1.11.4",
    "pyproj": "3.6.1",
    "matplotlib": "3.6.3",
    "kiwisolver": "0.0.0",
}


def test_ubuntu_system_packages_are_reused():
    reuse, install, problems = vm.plan_requirements(UBUNTU_24_04)
    assert not problems
    assert set(reuse) == {"numpy", "scipy", "pyproj", "matplotlib"}
    assert "numpy" not in {n for n, _ in install}


def test_package_folder_is_keyed_by_numpy_line_on_every_platform():
    import os

    assert os.path.basename(vm.VENV_DIR).startswith("env_py")


def test_constraints_can_be_limited_to_core_packages(tmp_path, monkeypatch):
    monkeypatch.setattr(vm, "VENV_DIR", str(tmp_path))
    full = open(vm._write_constraints(UBUNTU_24_04, skip=[]), encoding="utf-8").read()
    assert "kiwisolver==0.0.0" in full
    core = open(
        vm._write_constraints(UBUNTU_24_04, skip=[], only=["numpy", "scipy"]),
        encoding="utf-8",
    ).read()
    assert core.split() == ["numpy==1.26.4", "scipy==1.11.4"]
