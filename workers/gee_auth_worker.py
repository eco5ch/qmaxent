"""Background Google Earth Engine authentication for the QGIS UI."""

import traceback

from qgis.PyQt.QtCore import QThread, pyqtSignal


class GeeAuthWorker(QThread):
    """Authenticate in a browser and initialize Earth Engine off the UI thread."""

    status = pyqtSignal(str)
    result = pyqtSignal(bool, str)

    def __init__(self, project_id: str, parent=None, interactive=True):
        super().__init__(parent)
        self._project_id = project_id.strip()
        self._interactive = interactive

    def run(self):
        try:
            import ee

            self.status.emit("Checking saved Earth Engine credentials...")
            try:
                ee.Initialize(project=self._project_id)
            except Exception as err:
                if self.isInterruptionRequested():
                    return
                if not self._interactive:
                    raise RuntimeError(
                        "Saved GEE authentication failed. Request interactive authentication and complete Google login in the browser."
                    ) from err
                self.status.emit("Complete Google authorization in your web browser...")
                ee.Authenticate(auth_mode="localhost")
                ee.Initialize(project=self._project_id)

            if self.isInterruptionRequested():
                return
            # Force one tiny server request; Initialize alone does not prove
            # that the project is registered and permitted to use EE.
            ee.Number(1).getInfo()
            self.result.emit(True, "Earth Engine connected.")
        except Exception as exc:
            self.result.emit(False, f"{exc}\n{traceback.format_exc()}")
