"""QMaxent QGIS Plugin — main entry point."""

from qgis.core import Qgis, QgsMessageLog
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QAction


class QMaxentPlugin:
    """QGIS plugin class."""

    def __init__(self, iface):
        self.iface = iface
        self._main_dock = None
        self._setup_dock = None
        self._actions = []

    def initGui(self):
        # ── Dependency check ──────────────────────────────────────────────
        from .core.venv_manager import (
            cleanup_sidelined_venvs,
            ensure_venv_packages_available,
            get_venv_status,
        )
        from .i18n import tr

        # First, sweep up any venv folders that were renamed-aside in a
        # previous QGIS session because their .pyd files were locked at
        # remove time. The locks are gone now, so rmtree usually
        # succeeds. Best-effort: any folder still holding out gets
        # retried on the next launch.
        n_swept = cleanup_sidelined_venvs()
        if n_swept:
            QgsMessageLog.logMessage(
                f"QMaxent: cleaned up {n_swept} orphaned venv folder(s) from previous session",
                "QMaxent",
                Qgis.Info,
            )
        ready, msg = get_venv_status()
        if ready:
            ensure_venv_packages_available()
            QgsMessageLog.logMessage(f"QMaxent ready: {msg}", "QMaxent", Qgis.Info)
        else:
            QgsMessageLog.logMessage(
                f"QMaxent: dependencies not installed — {msg}", "QMaxent", Qgis.Warning
            )

        # ── Menu actions ──────────────────────────────────────────────────
        panel_action = QAction(tr("QMaxent Analysis"), self.iface.mainWindow())
        panel_action.triggered.connect(self._show_main_dock)
        self.iface.addPluginToMenu("QMaxent", panel_action)
        self._actions.append(panel_action)

        setup_action = QAction(tr("QMaxent Dependencies"), self.iface.mainWindow())
        setup_action.triggered.connect(self._show_setup_dock)
        self.iface.addPluginToMenu("QMaxent", setup_action)
        self._actions.append(setup_action)

        # Optional: a one-click way to fetch elapid's example dataset
        # so first-time users have working data without external setup.
        # Mirrors the convention of dismo, SDMtune, ENMeval, biomod2 —
        # all of which ship example data with their R packages.
        example_action = QAction(tr("Download Example Dataset..."), self.iface.mainWindow())
        example_action.triggered.connect(self._show_example_dialog)
        self.iface.addPluginToMenu("QMaxent", example_action)
        self._actions.append(example_action)

        # ── Auto-open docks ───────────────────────────────────────────────
        self._open_docks()
        # At QGIS start, plugins load before QGIS restores the saved
        # window layout, and that restore hides a dock that was closed
        # in the previous session. Without dependencies the setup dock
        # has to be visible, so show the docks again once QGIS is up.
        try:
            self.iface.initializationCompleted.connect(self._open_docks)
            self._init_connected = True
        except Exception:
            self._init_connected = False

    def _open_docks(self):
        """Show the analysis dock, and the setup dock in front of it
        while the dependencies are not installed."""
        from .core.venv_manager import get_venv_status

        ready, _ = get_venv_status()
        self._show_main_dock()
        if not ready:
            self._show_setup_dock()

    def _tabify_docks(self):
        """Keep the two docks as tabs of one panel.

        Stacked one above the other they need more height than a laptop
        screen has: the QGIS window then grows past the screen edge and
        the Run button and the status bar are out of reach.
        """
        if self._main_dock is None or self._setup_dock is None:
            return
        try:
            if self._main_dock.isFloating() or self._setup_dock.isFloating():
                return
            self.iface.mainWindow().tabifyDockWidget(self._main_dock, self._setup_dock)
        except Exception:
            pass

    def unload(self):
        if getattr(self, "_init_connected", False):
            try:
                self.iface.initializationCompleted.disconnect(self._open_docks)
            except Exception:
                pass
        for action in self._actions:
            self.iface.removePluginMenu("QMaxent", action)
        if self._main_dock:
            try:
                self._main_dock.shutdown()
            except Exception:
                pass
            self.iface.removeDockWidget(self._main_dock)
            self._main_dock.deleteLater()
            self._main_dock = None
        if self._setup_dock:
            self.iface.removeDockWidget(self._setup_dock)
            self._setup_dock.deleteLater()
            self._setup_dock = None

    def _show_main_dock(self):
        if self._main_dock is None:
            from .dialogs.main_dock import QMaxentMainDock

            self._main_dock = QMaxentMainDock(self.iface, self.iface.mainWindow())
            self.iface.addDockWidget(Qt.RightDockWidgetArea, self._main_dock)
        self._tabify_docks()
        self._main_dock.show()
        self._main_dock.raise_()

    def _show_setup_dock(self):
        if self._setup_dock is None:
            from .dialogs.setup_dock import SetupDockWidget

            self._setup_dock = SetupDockWidget(self.iface.mainWindow())
            self.iface.addDockWidget(Qt.RightDockWidgetArea, self._setup_dock)
        self._tabify_docks()
        self._setup_dock.show()
        self._setup_dock.raise_()

    def _show_example_dialog(self):
        """Open the example-data download dialog."""
        from .dialogs.example_data_dialog import ExampleDataDialog

        dlg = ExampleDataDialog(self.iface, self.iface.mainWindow())
        dlg.exec_()

    def get_main_dock(self):
        """Return the main dock (create if needed)."""
        if self._main_dock is None:
            self._show_main_dock()
        return self._main_dock
