"""QMaxent Setup Dock — dependency installation panel."""

import sys

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QFont
from qgis.PyQt.QtWidgets import (
    QComboBox,
    QDockWidget,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr


class SetupDockWidget(QDockWidget):
    """Guides the user through first-time dependency installation."""

    def __init__(self, parent=None):
        super().__init__(tr("QMaxent — Dependencies"), parent)
        self.setObjectName("QMaxentSetupDock")
        self.setAllowedAreas(Qt.LeftDockWidgetArea | Qt.RightDockWidgetArea)
        self._worker = None
        self._build_ui()
        self._refresh_status()

    def _build_ui(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Status
        status_group = QGroupBox(tr("Environment Status"))
        sg = QVBoxLayout(status_group)
        self.status_label = QLabel(tr("Checking..."))
        self.status_label.setWordWrap(True)
        sg.addWidget(self.status_label)
        layout.addWidget(status_group)

        # About — three sections:
        #   (1) Plugin info (author, version, license, repository)
        #   (2) Citation (how to cite this plugin in publications)
        #   (3) Dependencies (what gets installed and where)
        about_group = QGroupBox(tr("About"))
        ag = QVBoxLayout(about_group)

        # (1) Plugin info — compact rich-text block. Version is read
        # dynamically from metadata.txt so a stale hard-coded label can
        # never desync from the installed plugin's actual version. The
        # homepage and manual links sit next to the repository link so
        # users can find the public docs without first clicking through
        # GitHub.
        version_str = self._read_plugin_version() or "?"
        plugin_info = QLabel(
            tr(
                "<b>QMaxent</b> {version}<br>"
                "Author: Byeong-Hyeok Yu &lt;bhyu@knps.or.kr&gt;<br>"
                "License: MIT — Copyright © 2026 Byeong-Hyeok Yu<br>"
                "Homepage: "
                '<a href="https://osgeokr.github.io/qmaxent/">'
                "osgeokr.github.io/qmaxent</a><br>"
                "Manual: "
                '<a href="https://osgeokr.github.io/qmaxent/manual/">'
                "osgeokr.github.io/qmaxent/manual</a><br>"
                "Repository: "
                '<a href="https://github.com/osgeokr/qmaxent">'
                "github.com/osgeokr/qmaxent</a>"
            ).format(version=version_str)
        )
        plugin_info.setWordWrap(True)
        plugin_info.setOpenExternalLinks(True)
        plugin_info.setTextInteractionFlags(Qt.TextBrowserInteraction)
        ag.addWidget(plugin_info)

        # Note: Citation block is intentionally omitted from the UI; the
        # CITATION.cff file in the repository root provides programmatic
        # citation metadata (GitHub's "Cite this repository" button reads
        # it, and the project website renders it dynamically).

        # (2) Dependencies. The text is filled in by _refresh_status so it
        # always shows what this QGIS provides and what gets installed.
        self.info_text = QLabel("")
        self.info_text.setWordWrap(True)
        self.info_text.setStyleSheet("padding-top: 6px;")
        ag.addWidget(self.info_text)

        import os

        from ..core.venv_manager import CACHE_DIR

        home = os.path.expanduser("~")
        display = ("~" + CACHE_DIR[len(home) :]) if CACHE_DIR.startswith(home) else CACHE_DIR
        loc_label = QLabel(f"<small>{tr('Install location: ')}<code>{display}</code></small>")
        loc_label.setWordWrap(True)
        ag.addWidget(loc_label)
        layout.addWidget(about_group)

        # Old package folder of QMaxent <= 0.2.0 (shown only when found).
        self.legacy_group = QGroupBox(tr("Old package folder"))
        lg = QVBoxLayout(self.legacy_group)
        self.legacy_label = QLabel("")
        self.legacy_label.setWordWrap(True)
        lg.addWidget(self.legacy_label)
        self.legacy_btn = QPushButton(tr("Remove old folder..."))
        self.legacy_btn.clicked.connect(self._remove_legacy)
        lg.addWidget(self.legacy_btn)
        self.legacy_group.hide()
        layout.addWidget(self.legacy_group)

        # Buttons
        btn_row = QHBoxLayout()
        self.install_btn = QPushButton(tr("Install / Update Dependencies"))
        self.install_btn.setMinimumHeight(34)
        bold = QFont()
        bold.setBold(True)
        self.install_btn.setFont(bold)
        self.install_btn.clicked.connect(self._start_install)
        btn_row.addWidget(self.install_btn)

        self.cancel_btn = QPushButton(tr("Cancel"))
        self.cancel_btn.setMinimumHeight(34)
        self.cancel_btn.clicked.connect(self._cancel_install)
        self.cancel_btn.hide()
        btn_row.addWidget(self.cancel_btn)

        self.remove_btn = QPushButton(tr("Remove Environment"))
        self.remove_btn.setMinimumHeight(28)
        self.remove_btn.clicked.connect(self._remove_venv)
        btn_row.addWidget(self.remove_btn)
        layout.addLayout(btn_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)

        self.progress_label = QLabel("")
        self.progress_label.setWordWrap(True)
        self.progress_label.hide()
        layout.addWidget(self.progress_label)
        geoai = QGroupBox(tr("GeoAI (optional)"))
        geoai_layout = QVBoxLayout(geoai)
        note = QLabel(
            tr(
                "Install a separate Python runtime for OmniWaterMask and DeepForest. "
                "GeoAI is independent of the basic QMaxent dependencies."
            )
        )
        note.setWordWrap(True)
        geoai_layout.addWidget(note)
        self.geo_device = QComboBox()
        self.geo_device.addItem(tr("CPU (Default)"), "cpu")
        self.geo_device.addItem("GPU (NVIDIA CUDA 12.8)", "cuda")
        geoai_layout.addWidget(self.geo_device)
        self.geo_device.currentIndexChanged.connect(lambda _: self.refresh_geoai())
        self.geoai_status = QLabel()
        self.geoai_status.setWordWrap(True)
        self.geoai_status.setTextFormat(Qt.PlainText)
        geoai_layout.addWidget(self.geoai_status)
        self.geoai_progress = QProgressBar()
        geoai_layout.addWidget(self.geoai_progress)
        geoai_buttons = QHBoxLayout()
        self.geoai_install_btn = QPushButton(tr("Install GeoAI"))
        self.geoai_install_btn.clicked.connect(self._start_geoai_install)
        geoai_buttons.addWidget(self.geoai_install_btn)
        self.geoai_cancel_btn = QPushButton(tr("Cancel"))
        self.geoai_cancel_btn.clicked.connect(self._cancel_geoai_install)
        geoai_buttons.addWidget(self.geoai_cancel_btn)
        geoai_layout.addLayout(geoai_buttons)
        layout.addWidget(geoai)
        self._geo_worker = None
        self.refresh_geoai()

        layout.addStretch()
        # Scrollable, so the dock never needs more height than the screen
        # offers (a taller dock pushes the QGIS window past the screen
        # edge on laptops and hides the status bar).
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        scroll.setWidget(container)
        self.setWidget(scroll)

    def refresh_geoai(self, job=None):
        from ..workers.geoai_worker import geoai_status

        running = job is not None and job["state"] in ("running", "cancelling")
        self._geoai_job_id = job["job_id"] if running else None
        self.geoai_progress.setVisible(running)
        self.geo_device.setEnabled(not running)
        self.geoai_progress.setValue(job["progress"] if job else 0)
        self.geoai_cancel_btn.setVisible(running)
        self.geoai_cancel_btn.setEnabled(running and job["state"] != "cancelling")
        if running:
            self.geoai_status.setText(tr(job["message"]))
            self.geoai_install_btn.setEnabled(False)
        else:
            status = geoai_status(self.geo_device.currentData())
            message = (
                (
                    tr("GPU runtime ready.")
                    if status["device"] == "cuda"
                    else tr("GeoAI ready (Windows x64 / CPU).")
                )
                if status["ready"]
                else tr("GeoAI is not installed.")
                if status["supported"]
                else tr("GeoAI installation is currently available on Windows x64 only.")
            )
            if job and job["state"] in ("cancelled", "failed"):
                message = f"{message}\n{tr(job['message'])}"
            self.geoai_status.setText(message)
            self.geoai_install_btn.setEnabled(
                status["supported"] and not status["ready"] and self._worker is None
            )
        if running:
            self.install_btn.setEnabled(False)
            self.remove_btn.setEnabled(False)

    def _start_geoai_install(self):

        if (
            QMessageBox.question(
                self,
                tr("Install GeoAI"),
                tr(
                    "Download a private Python runtime for the selected device? "
                    "Internet and several GB of free disk space are recommended. "
                    "Your QGIS Python environment will not be modified."
                ),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            == QMessageBox.Yes
        ):
            try:
                from qgis.core import QgsApplication

                from ..workers.geoai_worker import GeoAIWorker

                self._geo_worker = GeoAIWorker(
                    {"install": True, "device": self.geo_device.currentData()}
                )
                self._geo_worker.setParent(QgsApplication.instance())
                self._geo_worker.progress.connect(self._geo_progress)
                self._geo_worker.result.connect(self._geo_done)
                self._geo_worker.finished.connect(self._geo_worker.deleteLater)
                self._geo_progress(0, "Starting installation...")
                self._geo_worker.start()
            except Exception as exc:
                self._geo_done(False, str(exc), {})

    def _geo_progress(self, n, msg):
        self.refresh_geoai(dict(job_id=True, state="running", message=msg, progress=n))

    def _cancel_geoai_install(self):
        if self._geo_worker:
            self._geo_worker.cancel()
            self.geoai_cancel_btn.setEnabled(False)

    def _geo_done(self, ok, msg, result):
        from qgis.core import QgsApplication

        from .geoai_tab import GeoAITab

        self._geo_worker = None
        self.install_btn.setEnabled(True)
        self.remove_btn.setEnabled(True)
        self._refresh_status()
        self.refresh_geoai(None if ok else dict(state="failed", message=msg, progress=0))
        for widget in QgsApplication.allWidgets():
            if isinstance(widget, GeoAITab):
                widget.refresh()

    @staticmethod
    def _read_plugin_version() -> str:
        """Return the plugin's `version=` line from metadata.txt.

        Reading at runtime instead of hard-coding keeps the About
        block in sync with the actual install — releasing a new
        plugin version no longer requires remembering to bump a
        second string buried in setup_dock.py.
        """
        import os

        meta_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "metadata.txt",
        )
        try:
            with open(meta_path, "r", encoding="utf-8") as f:
                for line in f:
                    if line.startswith("version="):
                        return line.split("=", 1)[1].strip()
        except OSError:
            pass
        return ""

    def _refresh_status(self):
        from ..core.venv_manager import get_venv_status

        ready, msg = get_venv_status()
        if ready:
            self.status_label.setText(f"✓ {msg}")
            self.status_label.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.status_label.setText(f"✗ {msg}")
            self.status_label.setStyleSheet("color: #cc0000; font-weight: bold;")
        self._refresh_info()

    def _refresh_info(self):
        """Fill the Dependencies text and the old-folder notice."""
        from ..core.venv_manager import describe_dependencies, find_legacy_folders

        try:
            info = describe_dependencies()
        except Exception:
            info = {"mode": "venv", "reuse": {}, "install": [], "problems": []}
        if info["mode"] == "reuse":
            parts = [
                tr(
                    "<b>Dependencies:</b><br>"
                    "QMaxent uses the Python packages that come with QGIS and "
                    "installs only the missing ones into its own folder. "
                    "The packages of QGIS are not changed."
                )
            ]
            if info["problems"]:
                parts.append(
                    "<span style='color:#cc0000'>" + "<br>".join(info["problems"]) + "</span>"
                )
            if info["reuse"]:
                parts.append(
                    tr("Used from QGIS:")
                    + "<br>&nbsp;&nbsp;"
                    + ", ".join(f"{n} {v}" for n, v in info["reuse"].items())
                )
            if info["install"]:
                parts.append(
                    tr("Installed by QMaxent (with a few small helper packages):")
                    + "<br>&nbsp;&nbsp;"
                    + ", ".join(info["install"])
                )
            if sys.platform in ("win32", "darwin"):
                parts.append(tr("Approximate size: ~150 MB"))
            else:
                parts.append(tr("Approximate size: ~350 MB"))
            self.info_text.setText("<br><br>".join(parts))
        else:
            self.info_text.setText(
                tr(
                    "<b>Dependencies:</b><br>"
                    "QMaxent installs its dependencies into an isolated virtual "
                    "environment so they do not affect QGIS.<br><br>"
                    "One-time setup installs:<br>"
                    "&nbsp;&nbsp;• elapid (Maxent engine)<br>"
                    "&nbsp;&nbsp;• rasterio, geopandas (spatial I/O)<br>"
                    "&nbsp;&nbsp;• scikit-learn, scipy, numpy<br>"
                    "&nbsp;&nbsp;• matplotlib (result plots)<br><br>"
                    "Approximate size: ~590 MB"
                )
            )

        try:
            legacy = find_legacy_folders()
        except Exception:
            legacy = []
        if legacy:
            self.legacy_label.setText(
                tr(
                    "A package folder of QMaxent 0.2.0 or earlier is still on "
                    "this computer (about 590 MB). This version does not use it:"
                )
                + "<br><code>"
                + "<br>".join(legacy)
                + "</code>"
            )
            self.legacy_group.show()
        else:
            self.legacy_group.hide()

    def _remove_legacy(self):
        from qgis.PyQt.QtWidgets import QMessageBox

        from ..core.venv_manager import find_legacy_folders, remove_legacy_folders

        folders = find_legacy_folders()
        if not folders:
            self._refresh_info()
            return
        reply = QMessageBox.question(
            self,
            tr("Old package folder"),
            tr(
                "Delete the old package folder?\n\n{folders}\n\n"
                "This version of QMaxent does not need it. If another QGIS "
                "profile on this computer still runs QMaxent 0.2.0 or earlier, "
                "that profile will have to install its dependencies again."
            ).format(folders="\n".join(folders)),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        removed, failed = remove_legacy_folders()
        if failed:
            QMessageBox.warning(
                self,
                tr("Old package folder"),
                tr(
                    "Could not delete:\n{folders}\n\n"
                    "Files in it are still in use by this QGIS session. "
                    "Restart QGIS and try again."
                ).format(folders="\n".join(p for p, _ in failed)),
            )
        self._refresh_info()

    def _start_install(self):
        from ..workers.deps_install_worker import DepsInstallWorker

        self.install_btn.hide()
        self.geoai_install_btn.setEnabled(False)
        self.remove_btn.hide()
        self.cancel_btn.show()
        self.progress_bar.setValue(0)
        self.progress_bar.show()
        self.progress_label.setText(tr("Starting installation..."))
        self.progress_label.show()
        self._worker = DepsInstallWorker(parent=self)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.start()

    def _cancel_install(self):
        if self._worker:
            self._worker.cancel()
        self.progress_label.setText(tr("Cancelling..."))

    def _on_progress(self, percent: int, message: str):
        self.progress_bar.setValue(percent)
        self.progress_label.setText(message)

    def _on_finished(self, success: bool, message: str):
        self.cancel_btn.hide()
        self.install_btn.show()
        self.remove_btn.show()
        self.progress_bar.hide()
        self.progress_label.hide()
        if success:
            from ..core.venv_manager import (
                INSTALLED_RESTART_MESSAGE,
                ensure_venv_packages_available,
            )

            ensure_venv_packages_available()
            if message == INSTALLED_RESTART_MESSAGE:
                # Packages of an earlier install are still loaded in this
                # session; they are replaced when QGIS starts again.
                self.status_label.setText(f"⚠ {tr(message)}")
                self.status_label.setStyleSheet("color: #b36b00; font-weight: bold;")
            else:
                self.status_label.setText(f"✓ {message}")
                self.status_label.setStyleSheet("color: green; font-weight: bold;")
        else:
            self.status_label.setText(f"✗ {message}")
            self.status_label.setStyleSheet("color: #cc0000;")
        self._worker = None
        self.refresh_geoai()

    def _remove_venv(self):
        from qgis.PyQt.QtWidgets import QMessageBox

        reply = QMessageBox.question(
            self,
            tr("Remove Environment"),
            tr(
                "Remove the QMaxent virtual environment?\n"
                "You will need to reinstall dependencies before using QMaxent again."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        from ..core.venv_manager import VENV_DIR, remove_venv

        ok, msg = remove_venv()
        # Always surface the outcome. The previous version dropped
        # this on the floor, so partial-removal cases (locked .pyd
        # files on Windows) were invisible to the user — and any
        # reinstall on top of a sidelined-or-half-removed folder
        # would produce the cryptic "init rasterio._base" cython
        # import error. Showing the message gives the user a chance
        # to restart QGIS first when relevant.
        if ok:
            # "Venv removed" is unremarkable; the long sideline message
            # is the one users actually need to see, so show it as info.
            if msg and msg != "Venv removed" and msg != "Venv does not exist":
                self._show_outcome_dialog(
                    QMessageBox.Information,
                    msg,
                    VENV_DIR,
                )
        else:
            self._show_outcome_dialog(
                QMessageBox.Warning,
                msg,
                VENV_DIR,
            )
        self._refresh_status()

    def _show_outcome_dialog(self, icon, message: str, venv_dir: str):
        """Show the remove-venv outcome with an [Open folder] button.

        Used for both the sidelined-success info and the rename-failure
        error. The auxiliary button calls the OS-native file manager so
        the user can complete a manual delete in one click instead of
        copying the path out of the message and pasting into Explorer.
        """
        import os
        import subprocess
        import sys

        from qgis.PyQt.QtWidgets import QMessageBox

        mbox = QMessageBox(self)
        mbox.setIcon(icon)
        mbox.setWindowTitle(tr("Remove Environment"))
        mbox.setText(message)

        # Only offer the open-folder button when the folder actually
        # exists on disk — otherwise the button would launch a window
        # at a non-existent path on some platforms.
        target = (
            venv_dir
            if os.path.isdir(venv_dir)
            else (os.path.dirname(venv_dir) if os.path.isdir(os.path.dirname(venv_dir)) else None)
        )
        open_btn = None
        if target:
            open_btn = mbox.addButton(
                tr("Open folder in file manager"),
                QMessageBox.ActionRole,
            )
        ok_btn = mbox.addButton(QMessageBox.Ok)
        mbox.setDefaultButton(ok_btn)
        mbox.exec_()

        if open_btn is not None and mbox.clickedButton() is open_btn:
            try:
                if sys.platform == "win32":
                    os.startfile(target)  # noqa: S606  Windows-only
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", target])
                else:
                    subprocess.Popen(["xdg-open", target])
            except Exception as e:
                # File manager launch failure is not fatal — the user
                # still has the path in the message above. Log it for
                # diagnostics and move on silently.
                from qgis.core import Qgis, QgsMessageLog

                QgsMessageLog.logMessage(
                    f"Could not open file manager for {target}: {e}",
                    "QMaxent",
                    Qgis.Warning,
                )
