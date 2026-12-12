# Dependencies

QMaxent's modeling engine is the
[elapid](https://github.com/earth-chris/elapid) Python library. It works
together with [rasterio](https://rasterio.readthedocs.io/),
[geopandas](https://geopandas.org/),
[scikit-learn](https://scikit-learn.org/),
[matplotlib](https://matplotlib.org/) and the numerical packages NumPy,
SciPy and pandas. QGIS already ships some of these. QMaxent **uses the
packages QGIS provides and installs only the missing ones** into its own
package folder, in versions that match the QGIS packages. Nothing inside
QGIS or your system Python is changed (see
[Where the packages are installed](#where-the-packages-are-installed)).

This is a one-time setup that usually takes about a minute.

## Step by step

### Step 1. Open the QMaxent Dependencies panel

The panel opens by itself right after the plugin is installed. You can
also open it at any time from the menu.

![Plugins menu with QMaxent and QMaxent Dependencies highlighted](images/steps/en/i04_menu_qmaxent_deps.png){ .qm-shot width="610" }

1. Open the **Plugins** menu.
2. Point to **QMaxent**.
3. Click **QMaxent Dependencies**.

### Step 2. Install the dependencies

![QMaxent Dependencies panel before the installation](images/steps/en/d01_deps_not_installed.png){ .qm-shot width="380" }

1. **Environment Status** reads *Dependencies not installed*.
2. Click **Install / Update Dependencies**.

The panel lists what will be used from QGIS and what QMaxent installs.
The missing packages are downloaded from [PyPI](https://pypi.org) into
`~/.qgis_qmaxent` (`%USERPROFILE%\.qgis_qmaxent` on Windows), the path
shown at the bottom of the panel. On Windows and macOS this is about
150 MB on disk; on Linux, where QGIS usually provides fewer of the
packages, about 350 MB. Allow one to three minutes on a typical
broadband connection. A progress bar and the package being installed are
shown below the button while you wait:

![QMaxent Dependencies panel while the packages are being installed](images/steps/en/d02_deps_installing.png){ .qm-shot width="380" }

### Step 3. Check that the environment is ready

![QMaxent Dependencies panel after the installation, with the green ready status](images/steps/en/d03_deps_ready.png){ .qm-shot width="380" }

1. **Environment Status** turns green and reads
   *✓ QMaxent environment ready*. You can close the panel and open
   **QMaxent Analysis**.

## Environment Status messages

| Message | Meaning |
|---|---|
| ✗ **Dependencies not installed** | First-time setup needed |
| ✓ **QMaxent environment ready** | Everything is installed and ready to model |
| ✗ **Dependencies need updating** | The package list or the installation method changed with a plugin upgrade. Click **Install / Update Dependencies** again |
| ⚠ **Installed. Restart QGIS to finish.** | The packages are installed, but packages of an earlier QMaxent version are still loaded in this QGIS session (for example right after a plugin upgrade). Restart QGIS once; nothing else has to be installed |

After installing, QMaxent also imports the packages inside the running
QGIS. **Run Maxent**, the export and **Load existing model** repeat this
check and tell you what to do (install, repair or restart) instead of
stopping with a Python error.

## What QMaxent uses and what it installs

QMaxent needs the following packages. The Dependencies panel shows, for
your QGIS, which of them come from QGIS and which QMaxent installed.

- **[elapid](https://github.com/earth-chris/elapid)**: the Maxent engine
    (maxnet algorithm, spatial cross-validation, projection); see
    Anderson (2023). Always installed by QMaxent, pinned to 1.0.3.
- **[scikit-learn](https://scikit-learn.org/)**: cross-validation, ROC,
    AUC; see Pedregosa et al. (2011). Installed by QMaxent (1.5.x, the
    series elapid 1.0.3 works with).
- **[rasterio](https://rasterio.readthedocs.io/)**: raster I/O.
- **[geopandas](https://geopandas.org/)**, **pandas**: vector I/O for
    presence points and tables.
- **[numpy](https://numpy.org/)**, **[scipy](https://scipy.org/)**: the
    numerical core; see Harris et al. (2020).
- **[matplotlib](https://matplotlib.org/)**: response curves, ROC,
    jackknife plots.
- **rtree**, **tqdm**, **openpyxl**, **pyproj** and a few small helper
    packages.

Which of these QGIS provides depends on the platform and the QGIS
version. Examples from QGIS 3.44:

| QGIS | Used from QGIS | Installed by QMaxent |
|---|---|---|
| Windows installer 3.44.3 | NumPy 1.26, SciPy, pandas, pyproj, Matplotlib, GeoPandas, openpyxl | elapid, scikit-learn, rasterio 1.4, rtree, tqdm |
| Windows installer 3.44.15 | NumPy 2.4, SciPy, pandas, pyproj, Matplotlib, GeoPandas, openpyxl | elapid, scikit-learn, rasterio 1.5, rtree, tqdm |
| macOS dmg 3.44.16 | NumPy 2.5, SciPy, pandas, pyproj, Matplotlib, GeoPandas, rasterio | elapid, scikit-learn, rtree, tqdm, openpyxl |
| Ubuntu 24.04 system packages | NumPy 1.26, SciPy, pyproj, Matplotlib | elapid, scikit-learn, rasterio, pandas, GeoPandas, rtree, tqdm, openpyxl |

!!! note "Why NumPy is never installed a second time"
    A running QGIS has already loaded its own NumPy before any plugin
    starts, and a process can hold only one copy of a package. If a
    plugin installs a newer NumPy and SciPy next to them, the new SciPy
    meets the old NumPy and training stops with errors such as
    *"module 'numpy' has no attribute 'long'"*. QMaxent 0.2.0 could do
    this. From 0.2.1 the packages QGIS ships are pinned while pip
    chooses the versions of the missing ones, so every package fits the
    NumPy that QGIS has loaded.

## Where the packages are installed

All packages QMaxent installs go into one folder inside
`~/.qgis_qmaxent` (`%USERPROFILE%\.qgis_qmaxent` on Windows). The folder
name carries the Python version and the NumPy series of your QGIS, for
example `env_py3.12_np1.26` or `env_py3.12_np2.4`. Two QGIS installations
with different NumPy series therefore keep separate folders and do not
disturb each other.

| Platform | How the packages are installed | Package location |
|---|---|---|
| **Windows** | The QGIS Python's own pip installs the missing packages into the QMaxent package folder (`pip install --target`). No separate Python interpreter is created. | `%USERPROFILE%\.qgis_qmaxent\env_py3.12_np2.4\Lib\site-packages` |
| **macOS** | Same as Windows, with the pip of the Python inside QGIS.app. | `~/.qgis_qmaxent/env_py3.12_np2.5/lib/python3.12/site-packages` |
| **Linux** | A Python virtual environment that can see the packages of the QGIS Python is created, and its pip installs the missing packages. A distribution Python often has no pip of its own; the virtual environment provides one. On Debian and Ubuntu this needs the `python3-venv` package. | `~/.qgis_qmaxent/env_py3.12_np1.26/lib/python3.12/site-packages` |

QMaxent only imports these packages inside QGIS, so it does not need an
interpreter of its own. On Windows, QGIS 3.44.15 and later cannot create
a working virtual environment (*"ensurepip ... returned non-zero exit
status 1"*, changed in 0.2.0), and the same holds for the Python inside
the macOS QGIS.app (changed in 0.2.1).

Two environment variables change this behaviour. Set them before you
start QGIS:

- **`QMAXENT_CACHE_DIR`**: use another folder instead of
  `~/.qgis_qmaxent`, for example when your home directory is not
  writable or has little free space.
- **`QMAXENT_FORCE_VENV=1`**: on Windows and macOS, go back to the
  virtual-environment method. Use it only for troubleshooting.

## Updating from 0.2.0 or earlier

After the plugin is updated to 0.2.1, the Dependencies panel opens and
reads *Dependencies not installed*, because the packages now go to a new
folder. Click **Install / Update Dependencies** once. If you had already
trained a model in the same QGIS session, the panel then reads
*Installed. Restart QGIS to finish.*; restart QGIS and continue.

The package folder of the earlier version (`venv_py3.12`, about 590 MB)
is no longer used. It does no harm, and the panel lists it under **Old
package folder** with a **Remove old folder...** button so that you can
free the disk space. You are asked to confirm before anything is
deleted.

## Remove Environment

Use **Remove Environment** to delete the entire QMaxent package folder
from disk. The packages that belong to QGIS are not touched. You might do this to free disk space, force a
fresh re-install when something is broken, or switch to a different
QMaxent version that pins different package versions.

After removal, the status banner returns to *Dependencies not installed*
and **Install / Update Dependencies** becomes available again.

## Troubleshooting

??? warning "Installation fails with a network or SSL error"
    Most often this is a corporate proxy or firewall blocking
    [PyPI](https://pypi.org). Ask your administrator to allow `pypi.org`
    and `files.pythonhosted.org`. The installer respects QGIS's proxy
    settings, so configuring those in **Settings → Options → Network**
    usually fixes it.

??? warning "Windows: 'ensurepip ... returned non-zero exit status 1'"
    You are running QMaxent 0.1.x with QGIS 3.44.15 or later. Upgrade
    the plugin to 0.2.0 or later, which installs the packages without a
    virtual environment on Windows, then click **Install / Update
    Dependencies** again.

??? warning "Training stops with \"module 'numpy' has no attribute 'long'\""
    This is QMaxent 0.2.0 on a QGIS that ships NumPy 1.x: the plugin
    installed a newer SciPy that does not fit the NumPy QGIS had loaded,
    although the panel reported the environment as ready. Upgrade the
    plugin to 0.2.1 or later and click **Install / Update Dependencies**
    once. No manual steps in the Python console are needed.

??? warning "Disk space exhausted during install"
    The installer needs roughly twice the final size as scratch space
    while extracting wheels. Free at least 1 GB on the drive that holds
    your home directory before retrying.

??? warning "“No module named …” after a successful install"
    Restart QGIS once. A package that was loaded from an earlier
    installation stays in memory until the process ends. From 0.2.1 the
    panel says so itself (*Installed. Restart QGIS to finish.*).

??? warning "Plugin starts but Run Maxent button is disabled"
    Open the **Dependencies** dialog and confirm the status is green. If
    it is, restart QGIS; if it is not, click **Install / Update
    Dependencies** again.

## Security note on the package folder

QMaxent's package folder is populated only from PyPI, by the QGIS
Python's pip on Windows and macOS and by a standard Python `venv` on
Linux. The plugin does not execute arbitrary code
from remote sources at runtime. Saved-model files (`.pkl`) are a separate
concern; see [Saving and reusing models](saving-models.md) for the
security note on loading pickle files from untrusted sources.
