"""Local-image GeoAI inference controls."""

from pathlib import Path

from qgis.core import QgsApplication, QgsProject, QgsRasterLayer, QgsVectorLayer
from qgis.gui import QgsMapLayerComboBox
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr
from ..workers.geoai_worker import GeoAIWorker, geoai_status


class GeoAITab(QWidget):
    def __init__(self, output_dir, parent=None):
        super().__init__(parent)
        self._directory = Path(output_dir)
        self.worker = None
        layout = QVBoxLayout(self)
        self.setup_state = QLabel()
        self.setup_state.setWordWrap(True)
        layout.addWidget(self.setup_state)
        form = QFormLayout()
        self.model = QComboBox()
        self.model.addItem(tr("Water Detection (OmniWaterMask)"), "omniwatermask")
        self.model.addItem(tr("Individual Tree Crown Detection (DeepForest)"), "deepforest")
        form.addRow(tr("Model:"), self.model)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        form.addRow(self.hint)
        self.device = QComboBox()
        self.device.addItem(tr("CPU (Default)"), "cpu")
        self.device.addItem("GPU (NVIDIA CUDA)", "cuda")
        form.addRow("Device", self.device)
        self.input = QLineEdit()
        form.addRow(tr("Input GeoTIFF:"), self._path_row(self.input, self._browse_input))
        self.bands = QLineEdit()
        form.addRow(tr("Band numbers:"), self.bands)
        self.score = QDoubleSpinBox()
        self.score.setRange(0, 1)
        self.score.setSingleStep(0.05)
        self.score.setValue(0.3)
        form.addRow(tr("Minimum confidence:"), self.score)
        self.output = QLineEdit()
        form.addRow(tr("Output file:"), self._path_row(self.output, self._browse_output))
        layout.addLayout(form)
        self.details = QGroupBox(tr("Advanced settings"))
        options = QFormLayout(self.details)
        self.nodata = QSpinBox()
        self.nodata.setRange(-2147483648, 2147483647)
        self.nodata.setValue(0)
        options.addRow(tr("Input NoData value:"), self.nodata)
        self.patch_size = QSpinBox()
        self.patch_size.setRange(32, 16384)
        self.patch_size.setValue(1000)
        self.overlap = QSpinBox()
        self.overlap.setRange(0, 999)
        self.overlap.setValue(300)
        self.patch_size.valueChanged.connect(lambda n: self.overlap.setMaximum(n - 1))
        options.addRow(tr("Inference patch size (pixels):"), self.patch_size)
        options.addRow(tr("Inference overlap size (pixels):"), self.overlap)
        self.overwrite = QCheckBox(tr("Overwrite existing output"))
        self.overwrite.setChecked(True)
        options.addRow(self.overwrite)
        layout.addWidget(self.details)
        row = QHBoxLayout()
        self.run = QPushButton(tr("Run GeoAI"))
        self.stop = QPushButton(tr("Stop"))
        self.run.clicked.connect(self._run)
        self.stop.clicked.connect(self._cancel)
        row.addWidget(self.run)
        row.addWidget(self.stop)
        layout.addLayout(row)

        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(250)
        layout.addWidget(self.log, 1)

        self.model.currentIndexChanged.connect(self._model_changed)
        self.device.currentIndexChanged.connect(lambda _: self.refresh())
        self._model_changed()
        self.refresh()

    @staticmethod
    def _path_row(edit, callback):
        row = QHBoxLayout()
        row.addWidget(edit, 1)
        button = QPushButton("…")
        button.clicked.connect(callback)
        row.addWidget(button)
        return row

    def _model_changed(self):
        water = self.model.currentData() == "omniwatermask"
        self.bands.setText("1,2,3,4" if water else "1,2,3")
        self.hint.setText(
            tr(
                "RGB + NIR bands in that order; use a cloud/shadow-masked image. "
                "The model may fetch water reference data online."
                if water
                else "8-bit RGB orthophoto with a projected CRS and pixels no larger than 1 m. "
                "Output is detection boxes, not a forest-cover mask."
            )
        )
        self.score.setEnabled(not water)
        self.details.setVisible(water)
        self.device.setEnabled(water)
        if not water:
            self.device.setCurrentIndex(0)
        self.output.setText(
            str(self._directory / ("water_mask.tif" if water else "tree_crowns.gpkg"))
        )

    def _browse_input(self):
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Select input GeoTIFF"), self.input.text(), "GeoTIFF (*.tif *.tiff)"
        )
        if path:
            self.input.setText(path)

    def _browse_output(self):
        water = self.model.currentData() == "omniwatermask"
        extension = ".tif" if water else ".gpkg"
        path, _ = QFileDialog.getSaveFileName(
            self,
            tr("Select output file"),
            self.output.text(),
            "GeoTIFF (*.tif)" if water else "GeoPackage (*.gpkg)",
        )
        if path:
            self.output.setText(path if path.lower().endswith(extension) else path + extension)

    def refresh(self, *, installing=False):
        if installing:
            self.setup_state.setText(tr("GeoAI is being installed in QMaxent Dependencies."))
            self.run.setEnabled(False)
            self.stop.setEnabled(False)
            return

        device = self.device.currentData()
        state = geoai_status(device)
        self.setup_state.setText(
            (
                tr("GPU runtime ready.")
                if device == "cuda"
                else tr("GeoAI ready (Windows x64 / CPU).")
            )
            if state["ready"]
            else tr("Install GPU (NVIDIA CUDA) from QMaxent Dependencies.")
            if device == "cuda" and state["supported"]
            else tr("GeoAI is not installed. Install it from QMaxent Dependencies.")
            if state["supported"]
            else tr("GeoAI installation is currently available on Windows x64 only.")
        )
        self.run.setEnabled(state["ready"] and not self.worker)
        self.stop.setEnabled(bool(self.worker))

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh()

    def _run(self):
        if self.worker:
            return
        try:
            bands = [int(value.strip()) for value in self.bands.text().split(",")]
            config = self._config(
                self.model.currentData(),
                self.input.text().strip(),
                self.output.text().strip(),
                bands,
                self.score.value(),
            )
            worker = GeoAIWorker(config)
            worker.setParent(QgsApplication.instance())
            worker.progress.connect(self._progress)
            worker.log.connect(self.log.appendPlainText)
            worker.result.connect(self._done)
            worker.finished.connect(worker.deleteLater)
            self.worker = worker
            self.progress.setValue(0)
            self.model.setEnabled(False)
            self.refresh()
            worker.start()
        except Exception as exc:
            self.status.setText(str(exc))

    def _cancel(self):
        if self.worker:
            self.worker.cancel()
            self.stop.setEnabled(False)

    def _progress(self, n, message):
        self.progress.setValue(n)
        self.status.setText(tr(message))

    def _done(self, ok, message, data):
        model = self.worker.config["model"]
        self.worker = None
        self.model.setEnabled(True)
        self.refresh()
        self.status.setText(tr(message))
        if ok:
            self.progress.setValue(100)
            try:
                self._load_geoai_result(data["path"], model)
            except Exception as exc:
                self.status.setText(str(exc))

    def _config(self, model, input, output, bands, score):
        if model not in ("omniwatermask", "deepforest"):
            raise ValueError(tr("Select OmniWaterMask or DeepForest."))
        if not geoai_status(self.device.currentData())["ready"]:
            raise ValueError(tr("Install GeoAI from QMaxent Dependencies first."))
        if (
            not isinstance(input, str)
            or not input.strip()
            or not isinstance(output, str)
            or not output.strip()
        ):
            raise ValueError(tr("Select an input GeoTIFF and an output file."))
        source, destination = Path(input).resolve(), Path(output).resolve()
        if not source.is_file() or source.suffix.lower() not in (".tif", ".tiff"):
            raise ValueError(tr("Input must be a local GeoTIFF."))
        water = model == "omniwatermask"
        if destination.suffix.lower() != (".tif" if water else ".gpkg"):
            raise ValueError(tr("Output must be .tif for OmniWaterMask or .gpkg for DeepForest."))
        if not destination.parent.is_dir():
            raise ValueError(tr("The output folder must already exist."))
        overwrite = water and self.overwrite.isChecked()
        if source == destination or (destination.exists() and source.samefile(destination)):
            raise ValueError(tr("Input and output must differ."))
        if destination.exists() and not overwrite:
            raise ValueError(tr("Output file already exists."))
        if destination.exists() and any(
            Path(layer.source().split("|")[0]).resolve() == destination
            for layer in QgsProject.instance().mapLayers().values()
            if layer.providerType() == "gdal" and Path(layer.source().split("|")[0]).is_absolute()
        ):
            raise ValueError(tr("Remove the existing output layer from QGIS first."))
        count = 4 if water else 3
        if bands is None:
            bands = list(range(1, count + 1))
        if (
            not isinstance(bands, list)
            or len(bands) != count
            or any(type(b) is not int or b < 1 for b in bands)
            or len(set(bands)) != count
        ):
            raise ValueError(f"Enter {count} distinct positive band numbers in model order.")
        if type(score) not in (int, float) or not 0 <= score <= 1:
            raise ValueError(tr("Minimum confidence must be between 0 and 1."))
        config = dict(
            model=model,
            input=str(source),
            output=str(destination),
            bands=list(bands),
            score=float(score),
        )
        if water:
            config.update(
                device=self.device.currentData(),
                no_data_value=self.nodata.value(),
                inference_patch_size=self.patch_size.value(),
                inference_overlap_size=self.overlap.value(),
                overwrite=overwrite,
            )
        return config

    def _load_geoai_result(self, path, model):
        water = model == "omniwatermask"
        layer = (
            QgsRasterLayer(path, "OmniWaterMask — water mask")
            if water
            else QgsVectorLayer(path + "|layername=crowns", "DeepForest — crown detections", "ogr")
        )
        if not layer.isValid():
            raise ValueError(f"Could not load GeoAI result: {path}")
        combos = self.window().findChildren(QgsMapLayerComboBox)
        states = [(c, c.blockSignals(True), c.currentLayer()) for c in combos]
        try:
            QgsProject.instance().addMapLayer(layer)
            for combo, _, selected in states:
                combo.setLayer(selected)
        finally:
            for combo, blocked, _ in states:
                combo.blockSignals(blocked)
