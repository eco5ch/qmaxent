"""Virtual environment manager for QMaxent QGIS Plugin.

Manages creation and verification of an isolated Python environment
for QMaxent's dependencies (elapid, rasterio, geopandas, etc.).

Adapted from GeoAI plugin's venv_manager.py (TerraLabAI team).
Key fix vs naive approach: sys.executable on Windows QGIS is qgis-bin.exe,
NOT python.exe.  Calling subprocess([sys.executable, "-m", "venv", ...])
launches another QGIS instance which treats "-m", "venv", VENV_DIR as
data source paths — producing the "invalid data source: -m / venv" errors.
We resolve the real Python interpreter explicitly via sys.prefix.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from typing import Callable, Dict, List, Optional, Tuple

from qgis.core import Qgis, QgsMessageLog, QgsSettings

PYTHON_VERSION = f"py{sys.version_info.major}.{sys.version_info.minor}"
CACHE_DIR = os.environ.get("QMAXENT_CACHE_DIR") or os.path.expanduser("~/.qgis_qmaxent")

_INSTALL_LOGIC_VERSION = "3"

# Version ranges QMaxent works with.
#
# Most of these packages already ship with QGIS (numpy, scipy, pandas,
# pyproj, matplotlib, geopandas, openpyxl in the Windows installers).
# A QGIS process can hold only one copy of a package, and QGIS loads its
# own numpy before any plugin runs. Installing a second numpy (or a scipy
# built for a different numpy) next to it therefore mixes two sets of
# packages in one process: with QGIS builds that ship numpy 1.x, a scipy
# wheel that needs numpy 2 fails on import (``module 'numpy' has no
# attribute 'long'``).
#
# So the rule is: a package that QGIS already provides in an accepted
# version is used as it is and is NOT installed again. Only the packages
# that are missing are downloaded, and pip is told (constraints file) to
# pick versions that fit the packages QGIS already has. The ranges below
# are the versions accepted for reuse and, for missing packages, the
# versions pip may choose from.
REQUIRED_PACKAGES: List[Tuple[str, str]] = [
    # numpy is never installed next to a QGIS that already has one; the
    # floor is the oldest numpy that rasterio 1.4 wheels accept.
    ("numpy", ">=1.24,<3"),
    ("pandas", ">=2.0,<4"),
    ("pyproj", ">=3.6,<4"),
    ("scipy", ">=1.11,<2"),
    # elapid 1.0.3 passes arguments to LogisticRegression that newer
    # scikit-learn releases removed, so the 1.5 line is kept.
    ("scikit-learn", ">=1.5,<1.6"),
    ("matplotlib", ">=3.6,<4"),
    # rasterio 1.4 wheels run on numpy 1.24+ and 2.x; rasterio 1.5 needs
    # numpy 2. pip picks the line that fits the numpy QGIS ships.
    ("rasterio", ">=1.4,<2"),
    ("rtree", ">=1.0,<2"),
    ("geopandas", ">=1.0,<2"),
    ("tqdm", ">=4.60,<5"),
    ("openpyxl", ">=3.1,<4"),
    ("earthengine-api", ">=1.5,<2"),
    # The Maxent engine is pinned to one release so that every QGIS
    # version runs the same model code (see NO_DEPS_PACKAGES).
    ("elapid", "==1.0.3"),
]

# Installed without letting pip follow their declared dependencies.
# elapid 1.0.3 declares numpy>=2 and pandas<3, which no single QGIS 3.44
# build satisfies (3.44.3 ships numpy 1.26, 3.44.15 ships pandas 3.0),
# although the code itself runs on both. Every package elapid imports is
# listed in REQUIRED_PACKAGES above, so nothing is left out.
NO_DEPS_PACKAGES = {"elapid"}

# QGIS's own numpy must be inside the accepted range; QMaxent does not
# put a second numpy in front of it.
_NEVER_SHADOW = {"numpy"}


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------


def _log(message: str, level=Qgis.Info):
    QgsMessageLog.logMessage(str(message), "QMaxent", level=level)


# ---------------------------------------------------------------------------
# Packages that QGIS already provides
# ---------------------------------------------------------------------------


def _norm_name(name: str) -> str:
    """PEP 503 normalised distribution name (scikit_learn -> scikit-learn)."""
    return re.sub(r"[-_.]+", "-", name or "").lower()


def _is_own_path(path: str) -> bool:
    """True for folders that QMaxent itself manages (current or legacy)."""
    ap = os.path.normcase(os.path.abspath(path))
    for root in (CACHE_DIR, os.path.expanduser("~/.qgis_qmaxent")):
        r = os.path.normcase(os.path.abspath(root))
        if ap == r or ap.startswith(r + os.sep):
            return True
    return False


def _base_search_paths() -> List[str]:
    """sys.path of the running QGIS without QMaxent's own package folder."""
    out = []
    for p in sys.path:
        if p and os.path.isdir(p) and not _is_own_path(p):
            out.append(p)
    return out


_BUNDLED_CACHE: Optional[Dict[str, str]] = None


def get_bundled_packages(paths: Optional[List[str]] = None) -> Dict[str, str]:
    """Return ``{normalised name: version}`` of the packages QGIS provides.

    Reads the ``*.dist-info`` metadata on sys.path (QMaxent's own folder
    excluded) without importing anything. When a package appears twice,
    the first hit in sys.path order wins, because that is the copy an
    ``import`` would load.
    """
    global _BUNDLED_CACHE
    if paths is None and _BUNDLED_CACHE is not None:
        return dict(_BUNDLED_CACHE)
    import importlib.metadata as md

    found: Dict[str, str] = {}
    for p in paths if paths is not None else _base_search_paths():
        try:
            for dist in md.distributions(path=[p]):
                name = dist.metadata["Name"] if dist.metadata else None
                if name and dist.version:
                    found.setdefault(_norm_name(name), str(dist.version))
        except Exception as e:  # unreadable folder or broken metadata
            _log(f"Could not read package metadata in {p}: {e}", Qgis.Warning)
    if paths is None:
        _BUNDLED_CACHE = dict(found)
    return found


def _packaging():
    """(Version, SpecifierSet) from packaging, or pip's bundled copy."""
    try:
        from packaging.specifiers import SpecifierSet
        from packaging.version import Version
    except Exception:
        from pip._vendor.packaging.specifiers import SpecifierSet
        from pip._vendor.packaging.version import Version
    return Version, SpecifierSet


def _version_in_spec(version: str, spec: str) -> bool:
    if not spec:
        return True
    try:
        Version, SpecifierSet = _packaging()
        return SpecifierSet(spec).contains(Version(version), prereleases=True)
    except Exception:
        return False


def plan_requirements(
    bundled: Optional[Dict[str, str]] = None,
) -> Tuple[Dict[str, str], List[Tuple[str, str]], List[str]]:
    """Split REQUIRED_PACKAGES into reuse / install / blocked.

    Returns ``(reuse, install, problems)``:
      reuse     {name: version} provided by QGIS in an accepted version
      install   [(name, spec)] that have to be downloaded
      problems  messages for packages that cannot be handled (the QGIS
                numpy is outside the accepted range)
    """
    if bundled is None:
        bundled = get_bundled_packages()
    reuse: Dict[str, str] = {}
    install: List[Tuple[str, str]] = []
    problems: List[str] = []
    for name, spec in REQUIRED_PACKAGES:
        have = bundled.get(_norm_name(name))
        if have and _version_in_spec(have, spec):
            reuse[name] = have
        elif have and _norm_name(name) in _NEVER_SHADOW:
            problems.append(
                f"This QGIS ships {name} {have}, but QMaxent needs {name}{spec}. "
                f"Please update QGIS (3.44 or newer)."
            )
        else:
            install.append((name, spec))
    return reuse, install, problems


def _env_dir_name() -> str:
    """Folder name of the package folder for this QGIS.

    The downloaded packages are chosen to fit the numpy that QGIS ships,
    so the folder is keyed by the Python version and the numpy line.
    Two QGIS installs with different numpy lines (3.44.3: numpy 1.26,
    3.44.15: numpy 2.4) then get separate folders instead of sharing
    one, and a folder written by QMaxent <= 0.2.0 (``venv_pyX.Y``) is
    never reused.
    """
    np_ver = get_bundled_packages().get("numpy")
    if np_ver:
        np_tag = "np" + ".".join(np_ver.split(".")[:2])
    else:
        np_tag = "npnone"
    return f"env_{PYTHON_VERSION}_{np_tag}"


# ---------------------------------------------------------------------------
# Dependency hash
# ---------------------------------------------------------------------------


def _compute_deps_hash() -> str:
    data = repr(REQUIRED_PACKAGES).encode("utf-8")
    data += _INSTALL_LOGIC_VERSION.encode("utf-8")
    return hashlib.md5(data, usedforsecurity=False).hexdigest()


def _read_deps_hash() -> Optional[str]:
    try:
        with open(DEPS_HASH_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except (OSError, IOError):
        return None


def _write_deps_hash():
    try:
        os.makedirs(os.path.dirname(DEPS_HASH_FILE), exist_ok=True)
        with open(DEPS_HASH_FILE, "w", encoding="utf-8") as f:
            f.write(_compute_deps_hash())
    except (OSError, IOError) as e:
        _log(f"Failed to write deps hash: {e}", Qgis.Warning)


# ---------------------------------------------------------------------------
# Subprocess helpers
# ---------------------------------------------------------------------------


def _get_qgis_proxy_settings() -> Optional[str]:
    try:
        from urllib.parse import quote as url_quote

        settings = QgsSettings()
        if not settings.value("proxy/proxyEnabled", False, type=bool):
            return None
        host = settings.value("proxy/proxyHost", "", type=str)
        if not host:
            return None
        port = settings.value("proxy/proxyPort", "", type=str)
        user = settings.value("proxy/proxyUser", "", type=str)
        password = settings.value("proxy/proxyPassword", "", type=str)
        url = "http://"
        if user:
            url += url_quote(user, safe="")
            if password:
                url += ":" + url_quote(password, safe="")
            url += "@"
        url += host
        if port:
            url += f":{port}"
        return url
    except Exception as e:
        _log(f"Could not read proxy settings: {e}", Qgis.Warning)
        return None


def _get_subprocess_kwargs() -> dict:
    """Platform-specific kwargs. Sets cwd=CACHE_DIR so subprocess args are
    not confused with QGIS data source paths in the working directory."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    kwargs: dict = {"cwd": CACHE_DIR}
    if sys.platform == "win32":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        kwargs["startupinfo"] = si
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return kwargs


def _get_clean_env_for_pip() -> dict:
    """Environment for running pip INSIDE the venv.

    Strips QGIS-specific paths so the venv pip uses only its own libraries.
    The venv's own python.exe does not need PYTHONHOME to locate its stdlib.
    """
    env = os.environ.copy()
    for var in (
        "PYTHONPATH",
        "PYTHONHOME",
        "VIRTUAL_ENV",
        "QGIS_PREFIX_PATH",
        "QGIS_PLUGINPATH",
        "PROJ_DATA",
        "PROJ_LIB",
        "GDAL_DATA",
        "GDAL_DRIVER_PATH",
    ):
        env.pop(var, None)
    env["PYTHONIOENCODING"] = "utf-8"
    proxy = _get_qgis_proxy_settings()
    if proxy:
        env.setdefault("HTTP_PROXY", proxy)
        env.setdefault("HTTPS_PROXY", proxy)
    return env


def _get_env_for_verify(site_packages: str) -> dict:
    """Environment for running ``import pkg`` inside the venv.

    Differs from ``_get_clean_env_for_pip`` in that PROJ_DATA / PROJ_LIB /
    GDAL_DATA are populated to point at the venv's bundled native data
    directories. Without this, rasterio / pyproj / pyogrio can fail their
    cython init step on Windows because the parent QGIS process's
    PROJ_DATA was stripped but no replacement was provided. The bundled
    wheel data dirs are usually findable by rasterio itself, but being
    explicit costs us nothing and removes a class of cryptic
    "init rasterio._base" failures from the verification pass.
    """
    env = _get_clean_env_for_pip()
    proj_candidates = []
    if os.path.isdir(os.path.join(site_packages, "pyproj")):
        # Only a pyproj that QMaxent installed gets its own PROJ data;
        # the QGIS pyproj keeps the PROJ data of QGIS (see _fix_proj_data).
        proj_candidates = [
            os.path.join(site_packages, "pyproj", "proj_dir", "share", "proj"),
            os.path.join(site_packages, "rasterio", "proj_data"),
            os.path.join(site_packages, "pyogrio", "proj_data"),
        ]
    for c in proj_candidates:
        if os.path.isfile(os.path.join(c, "proj.db")):
            env["PROJ_DATA"] = c
            env["PROJ_LIB"] = c
            break
    gdal_candidates = [
        os.path.join(site_packages, "rasterio", "gdal_data"),
        os.path.join(site_packages, "pyogrio", "gdal_data"),
    ]
    for c in gdal_candidates:
        if os.path.isdir(c):
            env["GDAL_DATA"] = c
            break
    return env


# ---------------------------------------------------------------------------
# Python executable resolution
# ---------------------------------------------------------------------------


def _verify_python(path: str) -> Optional[str]:
    """Quick sanity-check: run python --version and return path if OK."""
    try:
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        r = subprocess.run(
            [path, "-c", "import sys; print(sys.version)"],
            capture_output=True,
            text=True,
            timeout=15,
            env=env,
            **_get_subprocess_kwargs(),
        )
        if r.returncode == 0:
            _log(f"Python OK ({path}): {r.stdout.strip()[:60]}", Qgis.Info)
            return path
        _log(f"Python failed ({path}): {r.stderr.strip()[:120]}", Qgis.Warning)
    except Exception as e:
        _log(f"Python check error ({path}): {e}", Qgis.Warning)
    return None


def _get_qgis_python_windows() -> Optional[str]:
    """Find QGIS's bundled python.exe on Windows.

    On Windows, sys.executable is the QGIS application binary, not Python.
    sys.prefix points to the Python apps directory, e.g.:
      C:\\Program Files\\QGIS 3.36\\apps\\Python312
      C:\\OSGeo4W\\apps\\Python312

    We look for python.exe there, then fall back to the parent directory.
    This mirrors GeoAI's _get_qgis_python() pattern exactly.
    """
    if sys.platform != "win32":
        return None

    candidates = [
        os.path.join(sys.prefix, "python.exe"),
        os.path.join(sys.prefix, "python3.exe"),
    ]
    # OSGeo4W puts python.exe one level up (e.g. C:\OSGeo4W\bin\python3.exe)
    parent = os.path.dirname(sys.prefix)
    candidates += [
        os.path.join(parent, "python.exe"),
        os.path.join(parent, "python3.exe"),
        os.path.join(parent, "bin", "python.exe"),
        os.path.join(parent, "bin", "python3.exe"),
    ]

    for candidate in candidates:
        if os.path.isfile(candidate):
            result = _verify_python(candidate)
            if result:
                return result

    _log(
        f"python.exe not found near sys.prefix ({sys.prefix}). "
        "Candidates tried: " + ", ".join(candidates),
        Qgis.Warning,
    )
    return None


def _get_linux_system_python() -> Optional[str]:
    """Find a usable python3 on Linux that includes the venv module."""
    if sys.platform in ("win32", "darwin"):
        return None

    candidates: List[str] = []

    # sys.executable on Linux QGIS is usually /usr/bin/python3 — try it first
    if sys.executable and os.path.isfile(sys.executable):
        real = os.path.realpath(sys.executable)
        if real not in candidates:
            candidates.append(real)

    import shutil as _shutil

    for name in ("python3", "python"):
        p = _shutil.which(name)
        if p and p not in candidates:
            candidates.append(p)

    for candidate in candidates:
        try:
            r = subprocess.run(
                [
                    candidate,
                    "-c",
                    "import sys, venv; print(sys.version_info.major, sys.version_info.minor)",
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if r.returncode == 0:
                parts = r.stdout.strip().split()
                if len(parts) == 2:
                    major, minor = int(parts[0]), int(parts[1])
                    if (major, minor) >= (3, 9):
                        _log(f"System Python: {candidate} ({major}.{minor})", Qgis.Info)
                        return candidate
            elif "No module named" in r.stderr and "venv" in r.stderr:
                _log(
                    f"{candidate} lacks venv module. Fix: sudo apt install python3-venv",
                    Qgis.Warning,
                )
        except Exception as e:
            _log(f"Checking {candidate}: {e}", Qgis.Warning)

    return None


def _get_qgis_python_macos() -> Optional[str]:
    """Find the Python interpreter inside QGIS.app.

    Inside a running QGIS ``sys.executable`` is the application binary,
    not Python, so it is only used when its name says it is a Python.
    The interpreter sits next to it (``Contents/MacOS/python``, dmg
    builds of QGIS 3.44) or under ``bin`` (earlier packages).
    """
    v = f"{sys.version_info.major}.{sys.version_info.minor}"
    names = ("python", "python3", f"python{v}")
    candidates: List[str] = []
    exe = sys.executable or ""
    if os.path.basename(exe).lower().startswith("python"):
        candidates.append(exe)
    folders = []
    if exe:
        folders += [os.path.dirname(exe), os.path.join(os.path.dirname(exe), "bin")]
    for prefix in (sys.prefix, getattr(sys, "base_prefix", sys.prefix)):
        folders += [
            os.path.join(prefix, "bin"),
            os.path.join(prefix, "..", "MacOS"),
            os.path.join(prefix, "..", "MacOS", "bin"),
        ]
    for folder in folders:
        for name in names:
            c = os.path.normpath(os.path.join(folder, name))
            if c not in candidates:
                candidates.append(c)
    for c in candidates:
        if os.path.isfile(c):
            py = _verify_python(c)
            if py:
                return py
    _log("Python not found in QGIS.app. Candidates tried: " + ", ".join(candidates), Qgis.Warning)
    return None


def _get_python_for_venv() -> str:
    """Return the real Python interpreter for creating venvs.

    Windows → sys.prefix/python.exe   (NOT sys.executable = qgis-bin.exe)
    Linux   → system python3 with venv module
    macOS   → the Python inside QGIS.app (see _get_qgis_python_macos)
    """
    if sys.platform == "win32":
        py = _get_qgis_python_windows()
        if py:
            return py
        raise RuntimeError(
            "Could not find python.exe for QGIS.\n"
            f"sys.prefix = {sys.prefix}\n"
            "Reinstall QGIS or set QMAXENT_CACHE_DIR to a writable location."
        )

    if sys.platform == "darwin":
        py = _get_qgis_python_macos()
        if py:
            return py
        raise RuntimeError(
            "Could not find the Python interpreter inside QGIS.app.\n"
            f"sys.executable = {sys.executable}\nsys.prefix = {sys.prefix}"
        )

    # Linux
    py = _get_linux_system_python()
    if py:
        return py
    raise RuntimeError(
        "No suitable Python3 found on Linux.\nInstall python3-venv: sudo apt install python3-venv"
    )


# ---------------------------------------------------------------------------
# Venv path helpers
# ---------------------------------------------------------------------------


def get_venv_python_path(venv_dir: str = None) -> str:
    venv_dir = venv_dir or VENV_DIR
    if sys.platform == "win32":
        return os.path.join(venv_dir, "Scripts", "python.exe")
    return os.path.join(venv_dir, "bin", "python3")


def get_venv_pip_path(venv_dir: str = None) -> str:
    venv_dir = venv_dir or VENV_DIR
    if sys.platform == "win32":
        return os.path.join(venv_dir, "Scripts", "pip.exe")
    return os.path.join(venv_dir, "bin", "pip")


def get_venv_site_packages(venv_dir: str = None) -> str:
    venv_dir = venv_dir or VENV_DIR
    if sys.platform == "win32":
        return os.path.join(venv_dir, "Lib", "site-packages")
    lib = os.path.join(venv_dir, "lib")
    if os.path.exists(lib):
        for entry in os.listdir(lib):
            if entry.startswith("python"):
                sp = os.path.join(lib, entry, "site-packages")
                if os.path.exists(sp):
                    return sp
    py = f"python{sys.version_info.major}.{sys.version_info.minor}"
    return os.path.join(venv_dir, "lib", py, "site-packages")


def _use_target_mode() -> bool:
    """Install packages with the QGIS Python's own pip into a plain
    package folder (``pip install --target``) instead of a venv.

    Why (v0.1.8): QGIS 3.44.15+ on Windows ships ``bin\\python3.exe`` as a
    launcher that does not honour pyvenv.cfg. A venv created from it runs
    as the base QGIS interpreter, so ``ensurepip`` inside the venv fails
    ("returned non-zero exit status 1") and installation stops before any
    package is downloaded. QMaxent only ever *imports* the packages in
    process (``ensure_venv_packages_available`` puts site-packages on
    sys.path), so a venv interpreter is not needed on Windows.

    macOS uses the same mode: the Python inside QGIS.app (universal dmg
    builds of QGIS 3.44) cannot bootstrap a venv either (``ensurepip``
    fails in the new environment), while its own pip works.

    Linux keeps a venv, created with ``--system-site-packages`` so that
    it sees the packages of the QGIS Python; only the missing packages
    are installed into it (see ``_install_missing``). A distribution
    Python often has no pip of its own, which the venv provides.

    Set QMAXENT_FORCE_VENV=1 to restore the old behaviour.
    QMAXENT_FORCE_TARGET=1 selects this mode on any platform (tests).
    """
    if os.environ.get("QMAXENT_FORCE_TARGET") == "1":
        return True
    return sys.platform in ("win32", "darwin") and os.environ.get("QMAXENT_FORCE_VENV") != "1"


# Package folder, keyed by the numpy line QGIS ships (see _env_dir_name).
# Windows: a plain folder (target mode). Linux / macOS: a venv that sees
# the packages of the QGIS Python. ``venv_pyX.Y`` was the folder of
# QMaxent <= 0.2.0 and is never reused.
VENV_DIR = os.path.join(CACHE_DIR, _env_dir_name())
DEPS_HASH_FILE = os.path.join(VENV_DIR, "deps_hash.txt")
INSTALL_PLAN_FILE = os.path.join(VENV_DIR, "install_plan.json")
PIP_LOG_FILE = os.path.join(VENV_DIR, "pip_install.log")


def _get_base_python_env() -> dict:
    """Environment for running the QGIS base Python as a child process.

    Keeps PYTHONHOME (the Windows QGIS Python needs it to find its stdlib)
    but drops PYTHONPATH (GRASS paths) and the user site, so pip and the
    verification step only see QGIS's own packages plus our folder.
    """
    env = os.environ.copy()
    for var in ("VIRTUAL_ENV", "PYTHONPATH"):
        env.pop(var, None)
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proxy = _get_qgis_proxy_settings()
    if proxy:
        env.setdefault("HTTP_PROXY", proxy)
        env.setdefault("HTTPS_PROXY", proxy)
    return env


def venv_exists(venv_dir: str = None) -> bool:
    venv_dir = venv_dir or VENV_DIR
    if _use_target_mode():
        return os.path.isdir(get_venv_site_packages(venv_dir))
    return os.path.isfile(get_venv_python_path(venv_dir))


# ---------------------------------------------------------------------------
# PROJ / GDAL path fix (critical for rasterio + QGIS coexistence)
# ---------------------------------------------------------------------------


def _ensure_qgis_pyproj_data() -> None:
    """Make sure the pyproj that ships with QGIS finds the PROJ data.

    Nothing is changed when pyproj already has a valid data directory,
    which is the normal case. Some QGIS builds (QGIS.app on macOS) rely
    on the application to tell PROJ where proj.db is, and pyproj then
    raises DataDirError on the first CRS. In that case the search paths
    QGIS itself uses for PROJ are handed to pyproj.
    """
    try:
        from pyproj import datadir
    except Exception:
        return
    try:
        datadir.get_data_dir()
        return
    except Exception:
        pass
    candidates: List[str] = []
    try:
        from qgis.core import QgsProjUtils

        candidates += [str(p) for p in QgsProjUtils.searchPaths()]
    except Exception:
        pass
    for var in ("PROJ_DATA", "PROJ_LIB"):
        candidates += [p for p in os.environ.get(var, "").split(os.pathsep) if p]
    bases = [sys.prefix, os.path.join(sys.prefix, "..")]
    if sys.executable:
        exe_dir = os.path.dirname(sys.executable)
        bases += [exe_dir, os.path.join(exe_dir, "..")]
    for base in bases:
        candidates += [
            os.path.join(base, "share", "proj"),
            os.path.join(base, "Resources", "proj"),
            os.path.join(base, "Resources", "qgis", "proj"),
        ]
    for c in candidates:
        c = os.path.normpath(c)
        if os.path.isfile(os.path.join(c, "proj.db")):
            try:
                datadir.set_data_dir(c)
                _log(f"pyproj had no PROJ data directory; using {c}", Qgis.Info)
            except Exception as exc:
                _log(f"Could not set pyproj data dir ({c}): {exc}", Qgis.Warning)
            return
    _log("pyproj has no PROJ data directory and none was found in QGIS", Qgis.Warning)


def _fix_proj_data(site_packages: str) -> None:
    """Point a pyproj that QMaxent installed at its own PROJ data.

    Only when pyproj lives in QMaxent's package folder. The pyproj that
    ships with QGIS uses QGIS's own PROJ library and data; pointing it
    at the proj.db of another PROJ build (for example the one inside
    the rasterio wheel) can break coordinate transforms, so it is left
    untouched.
    """
    if os.path.isdir(os.path.join(site_packages, "pyproj")):
        candidate = os.path.join(site_packages, "pyproj", "proj_dir", "share", "proj")
        if os.path.isfile(os.path.join(candidate, "proj.db")):
            try:
                import pyproj.datadir

                pyproj.datadir.set_data_dir(candidate)
                _log(f"Set pyproj.datadir={candidate}", Qgis.Info)
            except Exception as exc:
                _log(f"Could not set pyproj data dir ({candidate}): {exc}", Qgis.Warning)
    else:
        _ensure_qgis_pyproj_data()
    for candidate in [
        os.path.join(site_packages, "rasterio", "gdal_data"),
        os.path.join(site_packages, "pyogrio", "gdal_data"),
    ]:
        if os.path.isdir(candidate):
            os.environ["GDAL_DATA"] = candidate
            _log(f"Set GDAL_DATA={candidate}", Qgis.Info)
            break


# ---------------------------------------------------------------------------
# sys.path injection
# ---------------------------------------------------------------------------


def _same_path(a: str, b: str) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def ensure_venv_packages_available() -> bool:
    """Put QMaxent's package folder on sys.path (no imports).

    Package folders of other QMaxent installs (an older plugin version,
    or the folder for a QGIS with another numpy line) are taken off
    sys.path, so that nothing is imported from them by accident.
    """
    if not venv_exists():
        _log("Venv does not exist", Qgis.Warning)
        return False
    site_packages = get_venv_site_packages()
    if not os.path.exists(site_packages):
        _log(f"site-packages not found: {site_packages}", Qgis.Warning)
        return False
    for p in list(sys.path):
        if p and _is_own_path(p) and not _same_path(p, site_packages):
            sys.path.remove(p)
            _log(f"Removed from sys.path: {p}", Qgis.Info)
    if not any(_same_path(p, site_packages) for p in sys.path if p):
        sys.path.insert(0, site_packages)
        _log(f"Added to sys.path: {site_packages}", Qgis.Info)
    # Folders created or filled after Python first looked at them are
    # otherwise not seen until the finder caches expire.
    import importlib

    importlib.invalidate_caches()
    _fix_proj_data(site_packages)
    return True


# ---------------------------------------------------------------------------
# Check inside the running QGIS
# ---------------------------------------------------------------------------

# (distribution, module to import). scipy.sparse and sklearn are the
# imports that fail first when the numpy in the process does not match.
_RUNTIME_MODULES: List[Tuple[str, str]] = [
    ("numpy", "numpy"),
    ("scipy", "scipy.sparse"),
    ("pandas", "pandas"),
    ("pyproj", "pyproj"),
    ("scikit-learn", "sklearn"),
    ("matplotlib", "matplotlib"),
    ("rasterio", "rasterio"),
    ("rtree", "rtree"),
    ("geopandas", "geopandas"),
    ("tqdm", "tqdm"),
    ("openpyxl", "openpyxl"),
    ("elapid", "elapid"),
]

RUNTIME_OK = "ok"
RUNTIME_MISSING = "missing"  # nothing installed yet
RUNTIME_RESTART = "restart"  # packages of another install are loaded
RUNTIME_BROKEN = "broken"  # an import fails

_RUNTIME_RESULT: Optional[Tuple[str, str]] = None


def _stale_loaded_modules(site_packages: str) -> List[str]:
    """Top-level modules already imported from another QMaxent folder.

    A loaded compiled module cannot be swapped inside a running process,
    so these stay in use until QGIS is restarted (for example right
    after the plugin was upgraded in the same session).
    """
    stale = set()
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None)
        if not f:
            continue
        try:
            if not _is_own_path(f):
                continue
            ap = os.path.normcase(os.path.abspath(f))
            cur = os.path.normcase(os.path.abspath(site_packages))
            if not ap.startswith(cur + os.sep):
                stale.add(name.split(".")[0])
        except Exception:
            continue
    return sorted(stale)


def _drop_orphaned_submodules(top: str) -> None:
    """After a failed import Python removes the package but keeps the
    submodules that had already loaded. Remove them, so a later attempt
    reports the real error instead of a half-imported package."""
    if top in sys.modules:
        return
    for name in [m for m in sys.modules if m.startswith(top + ".")]:
        sys.modules.pop(name, None)


def check_runtime(force: bool = False) -> Tuple[str, str]:
    """Import every required package inside this QGIS process.

    This is the check that matters for a model run: the separate-process
    check after installation (``verify_venv``) starts from an empty
    interpreter and cannot see which packages QGIS has already loaded.

    Returns ``(state, detail)`` with state one of RUNTIME_OK / MISSING /
    RESTART / BROKEN. A passing result is cached for the session.
    """
    global _RUNTIME_RESULT
    if _RUNTIME_RESULT is not None and not force:
        return _RUNTIME_RESULT

    ready, msg = get_venv_status()
    if not ready:
        return RUNTIME_MISSING, msg
    ensure_venv_packages_available()
    site_packages = get_venv_site_packages()

    stale = _stale_loaded_modules(site_packages)
    if stale:
        _log("Loaded from another QMaxent folder: " + ", ".join(stale), Qgis.Info)
        # Name the packages a user recognises first; private helper
        # modules (_loss, _cyutility ...) are left to the log.
        known = [m.split(".")[0] for _, m in _RUNTIME_MODULES]
        public = [s for s in stale if not s.startswith("_")]
        shown = [s for s in known if s in public] + [s for s in public if s not in known]
        return RUNTIME_RESTART, ", ".join((shown or stale)[:5])

    import importlib

    for dist, module in _RUNTIME_MODULES:
        try:
            importlib.import_module(module)
        except Exception as e:
            _drop_orphaned_submodules(module.split(".")[0])
            first = str(e).strip().splitlines()[0] if str(e).strip() else ""
            detail = f"{dist}: {type(e).__name__}: {first}"[:300]
            _log(f"In-process check failed: {detail}", Qgis.Warning)
            return RUNTIME_BROKEN, detail

    _RUNTIME_RESULT = (RUNTIME_OK, "")
    _log("In-process check passed", Qgis.Success)
    return _RUNTIME_RESULT


def reset_runtime_check() -> None:
    """Forget a cached check result (after install or removal)."""
    global _RUNTIME_RESULT
    _RUNTIME_RESULT = None


class DependencyError(RuntimeError):
    """Raised by require_runtime(); ``state`` is a RUNTIME_* value."""

    def __init__(self, state: str, detail: str):
        super().__init__(f"{state}: {detail}")
        self.state = state
        self.detail = detail


def require_runtime() -> None:
    """Make the packages importable or raise DependencyError.

    Call this instead of ``ensure_venv_packages_available`` right before
    code that imports elapid / rasterio / geopandas.
    """
    state, detail = check_runtime()
    if state != RUNTIME_OK:
        raise DependencyError(state, detail)


# ---------------------------------------------------------------------------
# Venv creation
# ---------------------------------------------------------------------------


def create_venv(
    progress_callback: Optional[Callable[[int, str], None]] = None,
) -> Tuple[bool, str]:
    """Create the virtual environment using the QGIS-bundled Python.

    CRITICAL: uses _get_python_for_venv(), NOT sys.executable.
    On Windows, sys.executable == qgis-bin.exe and would launch another
    QGIS instance, treating the subprocess arguments as data source paths.
    """
    _log(f"Creating venv at: {VENV_DIR}", Qgis.Info)
    if progress_callback:
        progress_callback(5, "Locating Python interpreter...")

    if _use_target_mode():
        # Only the package folder is needed (see _use_target_mode).
        try:
            os.makedirs(get_venv_site_packages(), exist_ok=True)
        except OSError as e:
            return False, f"Cannot create package folder: {e}"
        _log("Package folder ready (target mode, no venv interpreter)", Qgis.Info)
        if progress_callback:
            progress_callback(12, "Package folder ready")
        return True, "Package folder ready"

    try:
        system_python = _get_python_for_venv()
    except RuntimeError as e:
        return False, str(e)

    _log(f"Using Python for venv: {system_python}", Qgis.Info)
    if progress_callback:
        progress_callback(8, "Creating virtual environment...")

    # Keep full environment (including PYTHONHOME) — the system Python needs
    # it to find its own stdlib when spawned as a child process.
    env = os.environ.copy()
    env.pop("VIRTUAL_ENV", None)
    env["PYTHONIOENCODING"] = "utf-8"
    kwargs = _get_subprocess_kwargs()

    try:
        result = subprocess.run(
            [system_python, "-m", "venv", "--system-site-packages", VENV_DIR],
            capture_output=True,
            text=True,
            timeout=120,
            env=env,
            **kwargs,
        )
        if result.returncode != 0:
            err = result.stderr or result.stdout or f"exit {result.returncode}"
            _log(f"venv creation failed: {err}", Qgis.Critical)
            if os.path.exists(VENV_DIR):
                shutil.rmtree(VENV_DIR, ignore_errors=True)
            return False, f"Failed to create venv: {err[:400]}"

        # Bootstrap pip if missing (some QGIS builds exclude ensurepip)
        if not os.path.isfile(get_venv_pip_path()):
            _log("pip not in venv, bootstrapping via ensurepip...", Qgis.Info)
            r2 = subprocess.run(
                [get_venv_python_path(), "-m", "ensurepip", "--upgrade"],
                capture_output=True,
                text=True,
                timeout=60,
                env=env,
                **kwargs,
            )
            if r2.returncode != 0:
                err = r2.stderr or r2.stdout
                shutil.rmtree(VENV_DIR, ignore_errors=True)
                return False, f"pip bootstrap failed: {err[:200]}"

        _log("Venv created successfully", Qgis.Success)
        if progress_callback:
            progress_callback(12, "Virtual environment created")
        return True, "Virtual environment created"

    except subprocess.TimeoutExpired:
        shutil.rmtree(VENV_DIR, ignore_errors=True)
        return False, "Venv creation timed out"
    except Exception as e:
        shutil.rmtree(VENV_DIR, ignore_errors=True)
        return False, f"Error creating venv: {e}"


# ---------------------------------------------------------------------------
# Error detection helpers
# ---------------------------------------------------------------------------

_SSL_PATTERNS = [
    "ssl",
    "certificate verify failed",
    "SSLError",
    "CERTIFICATE_VERIFY_FAILED",
    "tlsv1 alert",
]
_NET_PATTERNS = [
    "connectionreseterror",
    "connection aborted",
    "remotedisconnected",
    "newconnectionerror",
    "network is unreachable",
    "name or service not known",
    "readtimeouterror",
    "connecttimeouterror",
]


def _is_ssl_error(s: str) -> bool:
    sl = s.lower()
    return any(p.lower() in sl for p in _SSL_PATTERNS)


def _is_network_error(s: str) -> bool:
    sl = s.lower()
    return not _is_ssl_error(s) and any(p in sl for p in _NET_PATTERNS)


def _pip_ssl_flags() -> List[str]:
    return [
        "--trusted-host",
        "pypi.org",
        "--trusted-host",
        "pypi.python.org",
        "--trusted-host",
        "files.pythonhosted.org",
    ]


def _pip_proxy_flags() -> List[str]:
    proxy = _get_qgis_proxy_settings()
    return ["--proxy", proxy] if proxy else []


# ---------------------------------------------------------------------------
# Package installation
# ---------------------------------------------------------------------------


def _run_pip(
    cmd: List[str],
    env: dict,
    progress_callback: Optional[Callable[[int, str], None]],
    cancel_check: Optional[Callable[[], bool]],
    pct_from: int,
    pct_to: int,
    header: str,
) -> Tuple[Optional[int], str]:
    """Run one pip command and return ``(exit code, output)``.

    The output is appended to PIP_LOG_FILE (kept after the run, so a
    failed or surprising install can be inspected) instead of a PIPE,
    which avoids the Windows QThread pipe deadlock. Exit code None means
    the user cancelled.
    """
    os.makedirs(os.path.dirname(PIP_LOG_FILE), exist_ok=True)
    with open(PIP_LOG_FILE, "a", encoding="utf-8", errors="replace") as out_f:
        out_f.write(f"\n===== {header} | {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n")
        out_f.write(" ".join(cmd) + "\n")
        out_f.flush()
        start_pos = out_f.tell()
        proc = subprocess.Popen(
            cmd,
            stdout=out_f,
            stderr=subprocess.STDOUT,
            env=env,
            **_get_subprocess_kwargs(),
        )

    start = time.monotonic()
    last_pos = start_pos
    span = max(pct_to - pct_from, 1)
    # pip's observable phases, mapped onto this command's share of the bar.
    phase = 0.0
    while proc.poll() is None:
        if cancel_check and cancel_check():
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
            return None, ""
        time.sleep(1)
        elapsed = time.monotonic() - start
        try:
            with open(PIP_LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
                f.seek(last_pos)
                chunk = f.read(4096)
                last_pos = f.tell()
            if chunk.strip() and progress_callback:
                last_line = chunk.strip().splitlines()[-1]
                chunk_l = chunk.lower()
                if "successfully installed" in chunk_l:
                    phase = max(phase, 1.0)
                elif "installing collected packages" in chunk_l:
                    phase = max(phase, 0.9)
                elif "downloading " in chunk_l:
                    phase = max(phase, 0.5)
                elif "collecting " in chunk_l:
                    phase = max(phase, 0.2)
                frac = max(phase, min(elapsed * 0.01, 0.85))
                progress_callback(pct_from + int(span * min(frac, 1.0)), last_line[:100])
        except Exception:
            pass
    proc.wait(timeout=30)

    try:
        with open(PIP_LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
            f.seek(start_pos)
            output = f.read()
    except Exception:
        output = ""
    return proc.returncode, output


def _pip_failure_message(returncode: int, output: str) -> str:
    _log(f"pip failed:\n{output[-2000:]}", Qgis.Critical)
    if _is_ssl_error(output):
        return "Installation failed: SSL certificate error"
    if _is_network_error(output):
        return "Installation failed: network error"
    return f"pip failed (exit {returncode}): {output[-400:]}"


def _write_constraints(
    bundled: Dict[str, str], skip: List[str], only: Optional[List[str]] = None
) -> str:
    """Write a pip constraints file that pins the packages QGIS ships.

    pip then has to choose versions of the missing packages that work
    with what is already there (for example rasterio 1.4 instead of 1.5
    when QGIS has numpy 1.26). Packages QMaxent replaces on purpose
    (``skip``) and versions pip cannot parse are left out. With ``only``
    just those packages are pinned (see ``_install_missing``).
    """
    Version, _ = _packaging()
    skip_n = {_norm_name(n) for n in skip}
    only_n = {_norm_name(n) for n in only} if only is not None else None
    lines = []
    for name, ver in sorted(bundled.items()):
        if name in skip_n or (only_n is not None and name not in only_n):
            continue
        try:
            Version(ver)
        except Exception:
            continue
        lines.append(f"{name}=={ver}")
    path = os.path.join(VENV_DIR, "constraints.txt")
    os.makedirs(VENV_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def _pins_from_report(report_path: str, bundled: Dict[str, str]) -> List[str]:
    """Read pip's ``--report`` JSON and return ``name==version`` pins for
    everything pip would install that QGIS does not already provide."""
    with open(report_path, "r", encoding="utf-8") as f:
        report = json.load(f)
    pins = []
    for item in report.get("install", []):
        meta = item.get("metadata", {})
        name, ver = meta.get("name"), meta.get("version")
        if not name or not ver:
            continue
        if bundled.get(_norm_name(name)) == ver:
            continue  # same version already in QGIS: do not duplicate it
        pins.append(f"{name}=={ver}")
    return sorted(pins, key=str.lower)


def _install_missing(
    progress_callback: Optional[Callable[[int, str], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> Tuple[bool, str]:
    """Install only what QGIS does not already provide.

    1. Read which packages QGIS ships (no import).
    2. Ask pip (``--dry-run --report``) which versions of the missing
       packages fit them; the QGIS packages are pinned by a constraints
       file, so pip never plans a second numpy / scipy / pandas.
    3. Install exactly that list with ``--no-deps``.

    Windows (target mode): the QGIS Python's own pip writes into the
    package folder (``--target``). Linux / macOS: the pip of the venv
    writes into the venv, which sees the QGIS packages.
    """
    target_mode = _use_target_mode()
    if target_mode:
        try:
            python = _get_python_for_venv()
        except RuntimeError as e:
            return False, str(e)
    else:
        python = get_venv_python_path()

    bundled = get_bundled_packages()
    reuse, need, problems = plan_requirements(bundled)
    if problems:
        return False, "\n".join(problems)
    _log(
        "Provided by QGIS (not installed again): "
        + ", ".join(f"{n} {v}" for n, v in reuse.items()),
        Qgis.Info,
    )
    _log("To install: " + ", ".join(f"{n}{s}" for n, s in need), Qgis.Info)

    site_packages = get_venv_site_packages()
    os.makedirs(site_packages, exist_ok=True)
    env = _get_base_python_env() if target_mode else _get_clean_env_for_pip()
    try:
        import site

        if getattr(site, "ENABLE_USER_SITE", False):
            # Keep pip's view of installed packages equal to what this
            # QGIS process can import.
            env.pop("PYTHONNOUSERSITE", None)
        elif not target_mode:
            env["PYTHONNOUSERSITE"] = "1"
    except Exception:
        pass
    common = (
        ["--disable-pip-version-check", "--prefer-binary"] + _pip_ssl_flags() + _pip_proxy_flags()
    )

    resolve_specs = [f"{n}{s}" for n, s in need if _norm_name(n) not in NO_DEPS_PACKAGES]
    direct_pins = [f"{n}{s}" for n, s in need if _norm_name(n) in NO_DEPS_PACKAGES]

    pins: List[str] = []
    if resolve_specs:
        if progress_callback:
            progress_callback(15, "Checking which packages QGIS already provides...")
        report_path = os.path.join(VENV_DIR, "pip_report.json")
        skip = [n for n, _ in need]
        # First every package QGIS ships is pinned. Some Linux system
        # packages carry a version pip cannot work with (kiwisolver
        # "0.0.0" on Ubuntu 24.04), which makes that impossible; then
        # only the packages QMaxent itself uses from QGIS, and numpy,
        # stay pinned and such helpers may be installed again.
        core_only = sorted(set(reuse) | _NEVER_SHADOW)
        rc, output = 1, ""
        for only in (None, core_only):
            constraints = _write_constraints(bundled, skip=skip, only=only)
            try:
                os.remove(report_path)
            except OSError:
                pass
            cmd = (
                [python, "-m", "pip", "install", "--dry-run", "--report", report_path]
                + ["-c", constraints]
                + common
                + resolve_specs
            )
            rc, output = _run_pip(
                cmd, env, progress_callback, cancel_check, 15, 30, "resolve (dry run)"
            )
            if rc is None:
                return False, "Installation cancelled"
            if rc == 0 or "ResolutionImpossible" not in (output or ""):
                break
            if only is None:
                _log(
                    "pip could not keep every QGIS package pinned; "
                    "retrying with the core packages only",
                    Qgis.Warning,
                )
        if rc != 0:
            return False, _pip_failure_message(rc, output)
        try:
            pins = _pins_from_report(report_path, bundled)
        except Exception as e:
            return False, f"Could not read pip's install plan: {e}"

    pins += direct_pins
    plan = {
        "qmaxent_install_logic": _INSTALL_LOGIC_VERSION,
        "python": sys.version.split()[0],
        "provided_by_qgis": reuse,
        "installed_by_qmaxent": pins,
    }
    try:
        with open(INSTALL_PLAN_FILE, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)
    except OSError as e:
        _log(f"Could not write install plan: {e}", Qgis.Warning)

    if not pins:
        if progress_callback:
            progress_callback(92, "Nothing to install")
        return True, "Dependencies installed"

    _log(f"Installing {len(pins)} packages: {', '.join(pins)}", Qgis.Info)
    if progress_callback:
        progress_callback(30, f"Installing {len(pins)} packages...")
    cmd = (
        [python, "-m", "pip", "install", "--no-deps", "--upgrade", "--no-warn-script-location"]
        + (["--target", site_packages] if target_mode else [])
        + common
        + pins
    )
    rc, output = _run_pip(cmd, env, progress_callback, cancel_check, 30, 90, "install")
    if rc is None:
        return False, "Installation cancelled"
    if rc != 0:
        return False, _pip_failure_message(rc, output)

    _log("All packages installed", Qgis.Success)
    if progress_callback:
        progress_callback(92, "Packages installed")
    return True, "Dependencies installed"


def install_dependencies(
    progress_callback: Optional[Callable[[int, str], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> Tuple[bool, str]:
    """Install the packages QMaxent needs.

    Only what QGIS does not already provide, see ``_install_missing``.
    """
    if not venv_exists():
        return False, "Venv does not exist"

    try:
        return _install_missing(progress_callback, cancel_check)
    except subprocess.TimeoutExpired:
        return False, "Installation timed out"
    except Exception as e:
        return False, f"Error during installation: {e}"


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------

_VERIFY_CODE = {
    "numpy": "import numpy; print(numpy.__version__)",
    "pandas": "import pandas; print(pandas.__version__)",
    "pyproj": "import pyproj; print(pyproj.__version__)",
    "scipy": "import scipy; print(scipy.__version__)",
    "scikit-learn": "import sklearn; print(sklearn.__version__)",
    "matplotlib": "import matplotlib; print(matplotlib.__version__)",
    "rasterio": "import rasterio; print(rasterio.__version__)",
    "rtree": "import rtree; print(rtree.__version__)",
    "geopandas": "import geopandas; print(geopandas.__version__)",
    "tqdm": "import tqdm; print(tqdm.__version__)",
    "elapid": "import elapid; print(elapid.__version__)",
    "earthengine-api": "import ee; print(ee.__version__)",
}


def verify_venv(
    progress_callback: Optional[Callable[[int, str], None]] = None,
) -> Tuple[bool, str]:
    if not venv_exists():
        return False, "Venv not found"

    site_packages = get_venv_site_packages()
    # Use the verify-specific environment so native modules (rasterio,
    # pyproj, pyogrio) can locate their bundled PROJ / GDAL data even
    # though the parent QGIS process strips PROJ_DATA via clean_env.
    env = _get_env_for_verify(site_packages)
    if _use_target_mode():
        # Same import order as inside QGIS: our folder first, then QGIS's
        # own site-packages.
        try:
            python = _get_python_for_venv()
        except RuntimeError as e:
            return False, str(e)
        base_env = _get_base_python_env()
        for k in ("PROJ_DATA", "PROJ_LIB", "GDAL_DATA"):
            if k in env:
                base_env[k] = env[k]
        base_env["PYTHONPATH"] = site_packages
        env = base_env
    else:
        python = get_venv_python_path()
    kwargs = _get_subprocess_kwargs()
    total = len(REQUIRED_PACKAGES)

    for i, (name, _) in enumerate(REQUIRED_PACKAGES):
        if progress_callback:
            progress_callback(
                92 + int(i / total * 7),
                f"Verifying {name}... ({i + 1}/{total})",
            )
        code = _VERIFY_CODE.get(name, f"import {name.replace('-', '_')}")
        try:
            r = subprocess.run(
                [python, "-c", code],
                capture_output=True,
                text=True,
                timeout=60,
                env=env,
                **kwargs,
            )
            if r.returncode != 0:
                # Show enough of the traceback to actually diagnose the
                # failure. The previous 300-char cap was truncating the
                # final line — the one that names the real cause (e.g.
                # "ImportError: numpy.core.multiarray failed to import"
                # for an ABI mismatch). 1200 chars comfortably covers
                # a multi-frame Python traceback.
                detail = (r.stderr or r.stdout)[:1200]
                _log(f"Verify failed {name}: {detail}", Qgis.Warning)
                return False, f"Package {name} is broken: {detail}"
        except subprocess.TimeoutExpired:
            return False, f"Verification timed out for {name}"
        except Exception as e:
            return False, f"Verification error for {name}: {e}"

    _log("All packages verified", Qgis.Success)
    if progress_callback:
        progress_callback(100, "All dependencies verified")
    return True, "Virtual environment ready"


# ---------------------------------------------------------------------------
# Quick status check (no subprocess — safe for main thread)
# ---------------------------------------------------------------------------


def _quick_check() -> Tuple[bool, str]:
    site_packages = get_venv_site_packages()
    if not os.path.exists(site_packages):
        return False, "site-packages not found"
    # Packages that QGIS provides are not in this folder; the engine
    # always is, and the plan file is written by a finished resolve.
    if not os.path.isfile(INSTALL_PLAN_FILE):
        return False, "install plan not found"
    for pkg_dir in ("elapid",):
        if not os.path.exists(os.path.join(site_packages, pkg_dir)):
            return False, f"{pkg_dir} not found"
    return True, "packages present"


def get_venv_status() -> Tuple[bool, str]:
    if not venv_exists():
        return False, "Dependencies not installed"
    ok, msg = _quick_check()
    if not ok:
        return False, f"Incomplete installation: {msg}"
    stored = _read_deps_hash()
    current = _compute_deps_hash()
    if stored and stored != current:
        return False, "Dependencies need updating"
    if not stored:
        _write_deps_hash()
    return True, (f"Ready (Python {sys.version_info.major}.{sys.version_info.minor})")


# ---------------------------------------------------------------------------
# Full orchestration
# ---------------------------------------------------------------------------

INSTALLED_RESTART_MESSAGE = "Installed. Restart QGIS to finish."


def create_venv_and_install(
    progress_callback: Optional[Callable[[int, str], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> Tuple[bool, str]:
    os.makedirs(CACHE_DIR, exist_ok=True)
    try:
        test = os.path.join(CACHE_DIR, ".write_test")
        with open(test, "w") as f:
            f.write("test")
        os.remove(test)
    except OSError as e:
        return False, f"Cannot write to {CACHE_DIR}: {e}"

    if not venv_exists():
        ok, msg = create_venv(progress_callback)
        if not ok:
            return False, msg
    else:
        _log("Venv already exists, skipping creation", Qgis.Info)
        if progress_callback:
            progress_callback(12, "Venv already exists")

    if cancel_check and cancel_check():
        return False, "Cancelled"

    ok, msg = install_dependencies(progress_callback, cancel_check)
    if not ok:
        return False, msg

    if cancel_check and cancel_check():
        return False, "Cancelled"

    ok, msg = verify_venv(progress_callback)
    if not ok:
        return False, f"Verification failed: {msg}"

    _write_deps_hash()

    # Last step: the same imports inside this QGIS process. A separate
    # process cannot tell whether the packages fit what QGIS has loaded.
    if progress_callback:
        progress_callback(99, "Checking inside QGIS...")
    reset_runtime_check()
    state, detail = check_runtime(force=True)
    if state == RUNTIME_RESTART:
        return True, INSTALLED_RESTART_MESSAGE
    if state != RUNTIME_OK:
        return False, f"Installed, but a package does not load inside QGIS ({detail})"
    return True, "QMaxent environment ready"


def describe_dependencies() -> dict:
    """What the setup panel tells the user about the packages.

    ``mode`` is always "reuse": QGIS's own packages are used and only
    the missing ones are installed.
    """
    reuse, install, problems = plan_requirements()
    return {
        "mode": "reuse",
        "reuse": reuse,
        "install": [f"{n} {s[2:]}" if s.startswith("==") else n for n, s in install],
        "problems": problems,
    }


def find_legacy_folders() -> List[str]:
    """Package folders written by QMaxent 0.2.0 or earlier.

    Those versions kept every package (about 590 MB) in ``venv_pyX.Y``.
    This version uses ``env_pyX.Y_np…`` and never reads the old folder,
    so it only takes up disk space. Only the active package location
    (CACHE_DIR) is searched. Folders for another numpy line (``env_…``)
    are not listed: another QGIS install on the same computer may be
    using them.
    """
    out = []
    try:
        names = sorted(os.listdir(CACHE_DIR))
    except OSError:
        return out
    for name in names:
        full = os.path.join(CACHE_DIR, name)
        if name.startswith("venv_py") and os.path.isdir(full):
            if not _same_path(full, VENV_DIR):
                out.append(full)
    return out


def remove_legacy_folders() -> Tuple[List[str], List[Tuple[str, str]]]:
    """Delete the folders from find_legacy_folders().

    Returns ``(removed, failed)``; ``failed`` holds ``(path, reason)``.
    A folder whose packages are loaded in this QGIS session (plugin
    upgraded without a restart) cannot be deleted until QGIS restarts.
    """
    removed, failed = [], []
    for path in find_legacy_folders():
        try:
            shutil.rmtree(path)
            removed.append(path)
            _log(f"Removed old package folder: {path}", Qgis.Info)
        except Exception as e:
            failed.append((path, str(e).splitlines()[0][:200] if str(e) else type(e).__name__))
            _log(f"Could not remove old package folder {path}: {e}", Qgis.Warning)
    return removed, failed


def cleanup_sidelined_venvs() -> int:
    """Best-effort delete of any orphaned ``<base>_orphaned_*`` folders
    sitting beside the active VENV_DIR.

    These are leftovers from a previous remove_venv() call that ran
    while QGIS still held .pyd handles. On a fresh QGIS start the OS
    has released those handles, so a plain rmtree usually succeeds.
    Anything that still can't be removed is silently skipped — it
    will be tried again on the next QGIS start.

    Returns the number of orphaned folders that were fully removed.
    Safe to call from initGui() on every QGIS launch.
    """
    parent = os.path.dirname(VENV_DIR)
    if not os.path.isdir(parent):
        return 0
    base = os.path.basename(VENV_DIR)
    n_removed = 0
    try:
        for entry in os.listdir(parent):
            if not entry.startswith(f"{base}_orphaned_"):
                continue
            full = os.path.join(parent, entry)
            try:
                shutil.rmtree(full)
                n_removed += 1
                _log(f"Cleaned up orphaned venv: {entry}", Qgis.Info)
            except Exception as e:
                # Files still locked — try again next start.
                _log(f"Could not yet clean {entry}: {e}", Qgis.Info)
    except OSError:
        pass
    return n_removed


def remove_venv() -> Tuple[bool, str]:
    """Remove the QMaxent virtual environment, robustly on Windows.

    On Windows, files inside the venv may be locked by the running
    QGIS process — any ``.pyd`` that ``ensure_venv_packages_available``
    caused to be imported (rasterio._base, numpy's _multiarray, etc.)
    is held open until QGIS itself exits. Plain ``shutil.rmtree``
    raises ``PermissionError`` on the first such file and bails out,
    leaving a partially-deleted folder behind. The next install then
    overlays new Python files on top of the stale ``.pyd`` — producing
    the cryptic ``init rasterio._base`` cython ImportError users see
    after Remove → Install while QGIS is still running.

    Strategy:
      1. Try a clean ``shutil.rmtree``. Most common case — succeeds
         when no native module from the venv was ever imported (e.g.
         user installed deps but never opened the analysis dock).
      2. On failure, **rename** VENV_DIR to ``<VENV_DIR>_orphaned_<ts>``.
         Renaming a folder only requires write access to the parent
         directory, which we have, so it succeeds even when files
         inside are locked. After the rename, VENV_DIR no longer
         exists and the next install will create a clean fresh venv
         — no overlay, no jumbled state.
      3. Best-effort delete of the sidelined folder with
         ``ignore_errors=True`` to free what we can; the locked
         ``.pyd``\u2009s stay until QGIS restarts, when
         ``cleanup_sidelined_venvs()`` finishes the job.
    """
    reset_runtime_check()
    if not os.path.exists(VENV_DIR):
        return True, "Venv does not exist"

    # Step 1: try the clean path first.
    try:
        shutil.rmtree(VENV_DIR)
        _log("Venv removed cleanly", Qgis.Success)
        cleanup_sidelined_venvs()
        return True, "Venv removed"
    except Exception as primary_err:
        _log(
            f"Clean rmtree failed ({primary_err}); falling back to sideline-by-rename strategy",
            Qgis.Warning,
        )

    # Step 2: rename the live VENV_DIR out of the way so a subsequent
    # install never overlays a half-deleted tree. We use a microsecond-
    # resolution suffix so multiple Remove→Install cycles in one QGIS
    # session don't collide.
    sidelined = f"{VENV_DIR}_orphaned_{int(time.time() * 1000)}"
    try:
        os.rename(VENV_DIR, sidelined)
        _log(f"Venv sidelined: {VENV_DIR} -> {sidelined}", Qgis.Warning)
    except Exception as rename_err:
        # Rename can fail too if the parent dir is itself locked
        # (rare on Windows, but possible with some antivirus tools).
        # In that case the user has to resolve it manually.
        # Add a plain-language explanation of what the OS-level
        # error code actually means in our context — raw "WinError 5
        # 액세스가 거부되었습니다" is technically correct but tells
        # users nothing actionable. The real meaning here is almost
        # always "Python is still holding .pyd handles inside the
        # folder, which only release when QGIS exits".
        return False, (
            f"Failed to remove the QMaxent virtual environment.\n\n"
            f"Reason: {rename_err}\n"
            f"(In plain terms: Python is still holding open handles "
            f"to native modules inside the folder — typically "
            f"rasterio, numpy, or pyproj that QGIS imported earlier "
            f"in this session. Windows does not allow renaming or "
            f"deleting a folder while any file inside it is open. "
            f"These handles are only released when QGIS itself "
            f"exits.)\n\n"
            f"This typically means QGIS is currently using files in:\n"
            f"  {VENV_DIR}\n\n"
            f"To resolve:\n"
            f"  1. Close QGIS completely.\n"
            f"  2. Delete the folder manually.\n"
            f"  3. Restart QGIS and click "
            f'"Install / Update Dependencies".'
        )

    # Step 3: best-effort cleanup. Anything still locked stays under
    # the _orphaned_ name and gets retried on next QGIS start.
    shutil.rmtree(sidelined, ignore_errors=True)
    cleanup_sidelined_venvs()

    if os.path.exists(sidelined):
        # Some locked files survived — be honest with the user.
        return True, (
            "Environment removed.\n\n"
            "Some files are still in use by the running QGIS process "
            "and were sidelined; they will be cleaned up automatically "
            "when you restart QGIS. The next install will start from "
            "a clean folder, so this does not block anything — but "
            "if you want a fully clean slate before reinstalling, "
            "close and reopen QGIS first."
        )
    return True, "Venv removed (after sideline)"
