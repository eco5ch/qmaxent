"""GBIF acquisition tab. Network requests run outside the GUI thread."""

import math
import os

from qgis.core import (
    QgsApplication,
    QgsCoordinateReferenceSystem,
    QgsCoordinateTransform,
    QgsProject,
    QgsVectorLayer,
)
from qgis.gui import QgsMapLayerComboBox
from qgis.PyQt.QtCore import QDate, Qt
from qgis.PyQt.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..bridge.gbif_bridge import save_gbif
from ..i18n import tr
from ..workers.gbif_worker import GbifWorker


class GbifTab(QWidget):
    def __init__(self, iface, output_dir, parent=None):
        super().__init__(parent)
        self._iface = iface
        self._dock = parent
        self._worker = None
        self._result = None
        self._taxon = None
        self._geometry = None
        self._download_config = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        self.search_group = QGroupBox(tr("Species search"))
        search_layout = QVBoxLayout(self.search_group)
        search_layout.addWidget(QLabel(tr("Scientific or Korean name:")))
        search_row = QHBoxLayout()
        self.query = QLineEdit()
        self.query.setPlaceholderText("Prionailurus bengalensis / 삵")
        self.query.returnPressed.connect(self._search)
        self.query.textChanged.connect(self._clear_selection)
        search_row.addWidget(self.query, 1)
        self.search_button = QPushButton(tr("Search GBIF"))
        self.search_button.clicked.connect(self._search)
        search_row.addWidget(self.search_button)
        search_layout.addLayout(search_row)
        self.results = QListWidget()
        self.results.setMinimumHeight(110)
        self.results.currentItemChanged.connect(self._select_taxon)
        search_layout.addWidget(self.results)
        layout.addWidget(self.search_group)
        self.selection = QLabel(tr("Select a species from the search results."))
        self.selection.setWordWrap(True)
        self.selection.setStyleSheet("padding: 6px; background: #eef8f1; color: #234b35;")
        layout.addWidget(self.selection)
        self.region_group = QGroupBox(tr("Download area and period"))
        form = QFormLayout(self.region_group)
        area_row = QHBoxLayout()
        self.area_source = QComboBox()
        self.area_source.addItem(tr("Layer extent"), "layer")
        self.area_source.addItem(tr("Current map extent"), "canvas")
        area_row.addWidget(self.area_source)
        self.area_layer = QgsMapLayerComboBox()
        self.area_layer.setAllowEmptyLayer(True)
        area_row.addWidget(self.area_layer, 1)
        apply = QPushButton(tr("Apply"))
        apply.clicked.connect(self._apply_area)
        area_row.addWidget(apply)
        form.addRow(tr("Area source:"), area_row)
        self.area_label = QLabel(tr("Select an area and click Apply."))
        self.area_label.setWordWrap(True)
        form.addRow(self.area_label)
        self.area_wkt = QLineEdit()
        self.area_wkt.setReadOnly(True)
        form.addRow(self.area_wkt)
        date_row = QHBoxLayout()
        self.start_date = QDateEdit(QDate(2020, 1, 1))
        self.end_date = QDateEdit(QDate.currentDate())
        for edit in (self.start_date, self.end_date):
            edit.setCalendarPopup(True)
            edit.setDisplayFormat("yyyy-MM-dd")
        date_row.addWidget(QLabel(tr("Start:")))
        date_row.addWidget(self.start_date)
        date_row.addWidget(QLabel(tr("End:")))
        date_row.addWidget(self.end_date)
        form.addRow(date_row)
        self.basis = QComboBox()
        for label, value in (
            ("Human Observation", "HUMAN_OBSERVATION"),
            ("All record types", ""),
            ("Machine Observation", "MACHINE_OBSERVATION"),
            ("Preserved Specimen", "PRESERVED_SPECIMEN"),
            ("Material Sample", "MATERIAL_SAMPLE"),
            ("Living Specimen", "LIVING_SPECIMEN"),
            ("Fossil Specimen", "FOSSIL_SPECIMEN"),
            ("Observation", "OBSERVATION"),
            ("Material Citation", "MATERIAL_CITATION"),
        ):
            self.basis.addItem(tr(label), value)
        form.addRow(tr("Record type:"), self.basis)
        self.maximum = QSpinBox()
        self.maximum.setRange(1, 100000)
        self.maximum.setValue(5000)
        form.addRow(tr("Maximum records:"), self.maximum)
        layout.addWidget(self.region_group)
        output_row = QHBoxLayout()
        output_row.addWidget(QLabel(tr("Output file:")))
        self.output = QLineEdit(os.path.join(output_dir, "gbif_occurrences.gpkg"))
        output_row.addWidget(self.output, 1)
        self.browse = QPushButton("...")
        self.browse.setMaximumWidth(32)
        self.browse.clicked.connect(self._browse)
        output_row.addWidget(self.browse)
        layout.addLayout(output_row)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(500)
        self.log.setMinimumHeight(90)
        layout.addWidget(self.log, 1)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        buttons = QHBoxLayout()
        self.download = QPushButton(tr("Download GBIF occurrences"))
        self.download.setMinimumHeight(34)
        self.download.clicked.connect(self._download)
        buttons.addWidget(self.download, 3)
        self.stop = QPushButton(tr("Stop download"))
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self._cancel)
        buttons.addWidget(self.stop, 1)
        layout.addLayout(buttons)
        self.status = QLabel(tr("Ready"))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def _clear_selection(self):
        self._taxon = None
        self.results.clear()
        self.selection.setText(tr("Select a species from the search results."))

    def _select_taxon(self, item, _previous=None):
        self._taxon = item.data(Qt.UserRole) if item else None
        if self._taxon:
            self.selection.setText(
                f"{self._taxon['korean']}  {self._taxon['name']} "
                f"[taxonKey={self._taxon['taxon_key']}; {self._taxon['rank']}]"
            )

    def _search(self):
        if self._worker is not None:
            return
        query = self.query.text().strip()
        if not query:
            self.status.setText(tr("Enter a scientific or Korean name."))
            return
        self._clear_selection()
        self._start_job("search", {"query": query})

    def _apply_area(self):
        try:
            if self.area_source.currentData() == "canvas":
                canvas = self._iface.mapCanvas()
                extent, crs = canvas.extent(), canvas.mapSettings().destinationCrs()
                name = tr("Current map extent")
            else:
                layer = self.area_layer.currentLayer()
                if layer is None or not layer.isValid():
                    raise ValueError(tr("Select a valid area layer."))
                extent, crs, name = layer.extent(), layer.crs(), layer.name()
            if not crs.isValid():
                raise ValueError(tr("The area has no valid CRS."))
            transform = QgsCoordinateTransform(
                crs, QgsCoordinateReferenceSystem(4326), QgsProject.instance()
            )
            bounds = transform.transformBoundingBox(extent)
            xmin, ymin, xmax, ymax = (
                bounds.xMinimum(),
                bounds.yMinimum(),
                bounds.xMaximum(),
                bounds.yMaximum(),
            )
            if not (
                all(math.isfinite(v) for v in (xmin, ymin, xmax, ymax))
                and -180 <= xmin < xmax <= 180
                and -90 <= ymin < ymax <= 90
            ):
                raise ValueError(tr("Invalid area extent. Choose a smaller region."))
            self._geometry = (
                f"POLYGON(({xmin:.8f} {ymin:.8f}, {xmax:.8f} {ymin:.8f}, "
                f"{xmax:.8f} {ymax:.8f}, {xmin:.8f} {ymax:.8f}, "
                f"{xmin:.8f} {ymin:.8f}))"
            )
            self.area_wkt.setText(self._geometry)
            self.area_label.setText(
                tr("Applied area: {name} (extent, EPSG:4326)").format(name=name)
            )
        except Exception as exc:
            self._geometry = None
            self.area_wkt.clear()
            self.status.setText(str(exc))

    def _browse(self):
        path, _ = QFileDialog.getSaveFileName(
            self, tr("Output file:"), self.output.text(), "GeoPackage (*.gpkg)"
        )
        if path:
            self.output.setText(path if path.lower().endswith(".gpkg") else path + ".gpkg")

    def _download(self):
        if self._worker is not None:
            return
        if not self._taxon:
            self.status.setText(tr("Select a species from the search results."))
            return
        if not self._geometry:
            self.status.setText(tr("Select an area and click Apply."))
            return
        if self.start_date.date() > self.end_date.date():
            self.status.setText(tr("Start date must not be after end date."))
            return
        path = self.output.text().strip()
        if not path.lower().endswith(".gpkg"):
            self.status.setText(tr("Output file must have a .gpkg extension."))
            return
        if (
            os.path.exists(path)
            and QMessageBox.question(
                self,
                "GBIF",
                tr("Replace the existing GeoPackage?"),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            != QMessageBox.Yes
        ):
            return
        config = {
            "taxon_key": self._taxon["taxon_key"],
            "geometry": self._geometry,
            "start_date": self.start_date.date().toString("yyyy-MM-dd"),
            "end_date": self.end_date.date().toString("yyyy-MM-dd"),
            "basis": self.basis.currentData(),
            "maximum": self.maximum.value(),
            "output": os.path.abspath(path),
            "taxon": dict(self._taxon),
        }
        self._download_config = config
        self._start_job("download", config)

    def _start_job(self, mode, config):
        self._result = None
        self._worker = GbifWorker(mode, config, QgsApplication.instance())
        self._worker.result.connect(self._collect_result)
        self._worker.progress.connect(self._update_progress)
        self._worker.finished.connect(self._job_finished)
        self._set_busy(True)
        self.progress.setValue(0)
        self.status.setText(
            tr("Searching GBIF...") if mode == "search" else tr("Downloading GBIF...")
        )
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _set_busy(self, busy):
        for widget in (
            self.search_group,
            self.region_group,
            self.output,
            self.browse,
            self.download,
        ):
            widget.setEnabled(not busy)
        self.stop.setEnabled(busy)

    def _collect_result(self, ok, payload, message):
        self._result = (ok, payload, message)

    def _update_progress(self, value, message):
        self.progress.setValue(value)
        if self.stop.isEnabled():
            self.status.setText(message)

    def _cancel(self):
        if self._worker:
            self._worker.cancel()
            self.stop.setEnabled(False)
            self.status.setText(tr("Stopping download..."))

    def _job_finished(self):
        worker = self._worker
        mode = worker.mode
        cancelled = worker.cancelled.is_set()
        self._worker = None

        self._set_busy(False)
        ok, payload, message = self._result or (False, None, "No GBIF response")
        if cancelled:
            ok, payload, message = False, None, "cancelled"
        if not ok:
            self.status.setText(tr("Download cancelled.") if message == "cancelled" else message)
            self.log.appendPlainText(self.status.text())
            return
        if mode == "search":
            for row in payload:
                item = QListWidgetItem(
                    f"{row['korean']}  {row['name']}  [{row['rank']}; {row['status']}; "
                    f"taxonKey={row['taxon_key']}]"
                )
                item.setData(Qt.UserRole, row)
                self.results.addItem(item)
            if payload:
                self.results.setCurrentRow(0)
                self.status.setText(
                    tr("Found {n} taxa. Select the intended species or subspecies.").format(
                        n=len(payload)
                    )
                )
            else:
                self.status.setText(
                    tr(
                        "No taxa found. Korean names must be registered in GBIF; try a scientific name."
                    )
                )
            return
        if not payload["records"]:
            self.status.setText(
                tr("No occurrences match the selected area, period and record type.")
            )
            self.log.appendPlainText(self.status.text())
            return
        try:
            config = self._download_config
            source = save_gbif(payload, config["output"], config["taxon"])
            layer = QgsVectorLayer(source, "GBIF — " + config["taxon"]["name"], "ogr")
            if not layer.isValid():
                raise RuntimeError("Could not load saved GBIF data")
            combos = self._dock.findChildren(QgsMapLayerComboBox)
            states = [(c, c.blockSignals(True), c.currentLayer()) for c in combos]
            try:
                QgsProject.instance().addMapLayer(layer)
                for combo, _, selected in states:
                    combo.setLayer(selected)
            finally:
                for combo, blocked, _ in states:
                    combo.blockSignals(blocked)
            self.progress.setValue(100)
            self.status.setText(
                tr("Saved {n} occurrences: {path}").format(
                    n=len(payload["records"]), path=config["output"]
                )
            )
            self.log.appendPlainText(self.status.text())
            self.log.appendPlainText(
                tr(
                    "Matching records: {total}; examined: {examined}; invalid coordinates: {skipped}."
                ).format(**payload)
            )
            if payload["truncated"]:
                self.log.appendPlainText(
                    tr("The maximum record limit was reached; this is a partial result.")
                )
        except Exception as exc:
            self.status.setText(str(exc))
            self.log.appendPlainText(str(exc))
