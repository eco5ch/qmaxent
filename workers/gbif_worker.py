"""Network-only GBIF tasks; QGIS objects are created by the UI thread."""

import threading

from qgis.PyQt.QtCore import QThread, pyqtSignal

from ..core.gbif_client import GbifClient


class GbifWorker(QThread):
    result = pyqtSignal(bool, object, str)
    progress = pyqtSignal(int, str)

    def __init__(self, mode, config, parent=None):
        super().__init__(parent)
        self.mode = mode
        self.config = config
        self.cancelled = threading.Event()

    def cancel(self):
        self.cancelled.set()

    def run(self):
        try:
            client = GbifClient(self.cancelled)
            payload = (
                client.search_species(self.config["query"])
                if self.mode == "search"
                else client.occurrences(self.config, self.progress.emit)
            )
            self.result.emit(True, payload, "")
        except InterruptedError:
            self.result.emit(False, None, "cancelled")
        except Exception as exc:
            self.result.emit(False, None, str(exc))
