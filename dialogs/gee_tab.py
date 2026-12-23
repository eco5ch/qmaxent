"""GEE acquisition tab; independent of the analysis workflows."""

import json
import os

from qgis.core import QgsApplication, QgsMapLayerProxyModel, QgsProject, QgsRasterLayer, QgsSettings
from qgis.gui import QgsMapLayerComboBox
from qgis.PyQt.QtCore import QDate, Qt
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tooltip, tr


class GeeTab(QWidget):
    def __init__(self, iface, output_dir, dock):
        super().__init__(dock)
        self._iface = iface
        self._output_dir = output_dir
        self._dock = dock
        self._build()
        self._region_selection = None
        self._on_gee_region_layer_changed(self._gee_region_layer.currentLayer())
        iface.mapCanvas().extentsChanged.connect(self._update_gee_region_summary)

    def shutdown(self):
        if self._gee_download_worker is not None:
            self._gee_download_worker.cancel()
        if self._gee_auth_worker is not None:
            self._gee_auth_worker.requestInterruption()

    def _load_outputs(self, paths):
        combos = self._dock.findChildren(QgsMapLayerComboBox)
        states = [(combo, combo.blockSignals(True), combo.currentLayer()) for combo in combos]
        count = 0
        try:
            for path in paths:
                name = os.path.splitext(os.path.basename(path))[0]
                layer = QgsRasterLayer(path, name)
                if layer.isValid():
                    QgsProject.instance().addMapLayer(layer)
                    self._dock._add_raster_item(
                        name, layer.id(), name in {"landcover", "dynamic_world"}
                    )
                    count += 1
        finally:
            for combo, blocked, selected in states:
                combo.setLayer(selected)
                combo.blockSignals(blocked)
        return count

    def _build(self):
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(10)

        intro = QLabel(
            tr(
                "Select an area of interest first, then choose environmental "
                "variables to acquire from Google Earth Engine."
            )
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #555; padding: 2px;")
        v.addWidget(intro)

        connection_grp = QGroupBox(tr("Google Earth Engine Connection"))
        connection_v = QVBoxLayout(connection_grp)
        project_row = QHBoxLayout()
        project_row.addWidget(QLabel(tr("Cloud project ID:")))
        self._gee_project_edit = QLineEdit()
        self._gee_project_edit.setPlaceholderText("my-earth-engine-project")
        self._gee_project_edit.setToolTip(
            tr("Enter your Earth Engine-enabled Google Cloud project ID, not your email address.")
        )
        self._gee_project_edit.setText(QgsSettings().value("QMaxent/geeProjectId", "", type=str))
        self._gee_project_edit.textChanged.connect(self._project_changed)
        project_row.addWidget(self._gee_project_edit, stretch=1)
        self._gee_connect_btn = QPushButton(tr("Connect Google account"))
        self._gee_connect_btn.clicked.connect(self._on_gee_connect_clicked)
        project_row.addWidget(self._gee_connect_btn)
        connection_v.addLayout(project_row)
        self._gee_connection_status = QLabel(tr("Not connected."))
        self._gee_connection_status.setStyleSheet("color: gray;")
        self._gee_connection_status.setWordWrap(True)
        connection_v.addWidget(self._gee_connection_status)
        v.addWidget(connection_grp)
        self._gee_connected = False
        self._gee_auth_worker = None

        # Step 1 — the AOI always comes before dataset selection.
        region_grp = QGroupBox(tr("1. Area of Interest"))
        region_v = QVBoxLayout(region_grp)
        source_row = QHBoxLayout()
        source_row.addWidget(QLabel(tr("Region source:")))
        self._gee_region_source = QComboBox()
        self._gee_region_source.addItem(tr("Current map canvas extent"), "canvas")
        self._gee_region_source.addItem(tr("Polygon layer boundary"), "layer")
        self._gee_region_source.addItem(tr("Selected polygon features"), "selection")
        self._gee_region_source.currentIndexChanged.connect(self._update_gee_region_controls)
        source_row.addWidget(self._gee_region_source, stretch=1)
        region_v.addLayout(source_row)

        layer_row = QHBoxLayout()
        self._gee_region_layer_lbl = QLabel(tr("Polygon layer:"))
        layer_row.addWidget(self._gee_region_layer_lbl)
        try:
            self._gee_region_layer = QgsMapLayerComboBox()
            self._gee_region_layer.setFilters(QgsMapLayerProxyModel.PolygonLayer)
            self._gee_region_layer.layerChanged.connect(
                self._on_gee_region_layer_changed, Qt.QueuedConnection
            )
        except Exception:
            self._gee_region_layer = QComboBox()
        layer_row.addWidget(self._gee_region_layer, stretch=1)
        region_v.addLayout(layer_row)

        self._gee_region_summary = QLabel("")
        self._gee_region_summary.setWordWrap(True)
        self._gee_region_summary.setStyleSheet("color: gray; font-size: 11px;")
        region_v.addWidget(self._gee_region_summary)
        v.addWidget(region_grp)

        # Step 2 — two deliberately separate variable families.
        variables_grp = QGroupBox(tr("2. Environmental Variables"))
        variables_v = QVBoxLayout(variables_grp)

        terrain_grp = QGroupBox(tr("Terrain and Land Cover"))
        terrain_v = QGridLayout(terrain_grp)
        self._gee_variable_checks = {}
        for index, (key, label, checked) in enumerate(
            (
                ("elevation", "DEM(SRTM)", True),
                ("dsm_alos", "DSM(ALOS)", False),
                ("slope", "Slope", True),
                ("aspect", "Aspect", False),
                ("landcover", "Landcover", True),
                ("dynamic_world", "Dynamic World", False),
            )
        ):
            cb = QCheckBox(label)
            if key == "dynamic_world":
                cb.setToolTip(
                    tr(
                        "Most frequent land-cover class (0–8) per pixel during the selected period. Native resolution: 10 m."
                    )
                )
                cb.stateChanged.connect(self._update_gee_optical_controls)
            cb.setChecked(checked)
            cb.stateChanged.connect(self._update_gee_ready_state)
            self._gee_variable_checks[key] = cb
            terrain_v.addWidget(cb, index // 2, index % 2)
        variables_v.addWidget(terrain_grp)

        from ..workers.gee_download_worker import OPTICAL_SOURCES

        optical_grp = QGroupBox(tr("Optical Indices"))
        optical_v = QGridLayout(optical_grp)
        self._gee_sensor = QComboBox()
        for sensor in OPTICAL_SOURCES:
            self._gee_sensor.addItem(sensor, sensor)
        self._gee_sensor.setCurrentText("Sentinel-2")
        self._gee_sensor.currentTextChanged.connect(
            lambda name: self._gee_sensor.setToolTip(OPTICAL_SOURCES[name])
        )
        self._gee_sensor.setToolTip(OPTICAL_SOURCES["Sentinel-2"])
        optical_v.addWidget(QLabel(tr("Satellite:")), 0, 0)
        optical_v.addWidget(self._gee_sensor, 0, 1, 1, 3)
        for index, (key, label, checked) in enumerate(
            (
                ("ndvi", "NDVI", True),
                ("evi", "EVI", False),
                ("ndwi", "NDWI", False),
                ("nbr", "NBR", False),
            )
        ):
            cb = QCheckBox(label)
            cb.setChecked(checked)
            cb.stateChanged.connect(self._update_gee_optical_controls)
            self._gee_variable_checks[key] = cb
            optical_v.addWidget(cb, 1 + index // 4, index % 4)
        variables_v.addWidget(optical_grp)

        worldclim_grp = QGroupBox(tr("WorldClim BIO Variables V1"))
        worldclim_v = QGridLayout(worldclim_grp)
        bio_descriptions = (
            "Annual mean temperature",
            "Mean diurnal range",
            "Isothermality",
            "Temperature seasonality",
            "Max temperature of warmest month",
            "Min temperature of coldest month",
            "Temperature annual range",
            "Mean temperature of wettest quarter",
            "Mean temperature of driest quarter",
            "Mean temperature of warmest quarter",
            "Mean temperature of coldest quarter",
            "Annual precipitation",
            "Precipitation of wettest month",
            "Precipitation of driest month",
            "Precipitation seasonality",
            "Precipitation of wettest quarter",
            "Precipitation of driest quarter",
            "Precipitation of warmest quarter",
            "Precipitation of coldest quarter",
        )
        for index, description in enumerate(bio_descriptions, start=1):
            key = f"bio{index:02d}"
            cb = QCheckBox(f"BIO{index}")
            cb.setToolTip(tr(description))
            cb.stateChanged.connect(self._update_gee_ready_state)
            self._gee_variable_checks[key] = cb
            position = index - 1
            worldclim_v.addWidget(cb, position // 5, position % 5)
        worldclim_note = QLabel(
            tr(
                "WorldClim V1 BIO: 1960–1990 climate normals, native pixel size "
                "about 927.67 m. Downloads are fixed to 1,000 m resolution."
            )
        )
        worldclim_note.setWordWrap(True)
        worldclim_note.setStyleSheet("color: gray; font-size: 11px;")
        worldclim_v.addWidget(worldclim_note, 4, 0, 1, 5)
        variables_v.addWidget(worldclim_grp)
        v.addWidget(variables_grp)

        optical_settings = QGroupBox(tr("3. Optical Indices / Dynamic World Period"))
        optical_settings_v = QVBoxLayout(optical_settings)
        dates_row = QHBoxLayout()
        dates_row.addWidget(QLabel(tr("Start date:")))
        self._gee_start_date = QDateEdit(QDate.currentDate().addYears(-1))
        self._gee_start_date.setCalendarPopup(True)
        self._gee_start_date.setDisplayFormat("yyyy-MM-dd")
        dates_row.addWidget(self._gee_start_date)
        dates_row.addWidget(QLabel(tr("End date:")))
        self._gee_end_date = QDateEdit(QDate.currentDate())
        self._gee_end_date.setCalendarPopup(True)
        self._gee_end_date.setDisplayFormat("yyyy-MM-dd")
        dates_row.addWidget(self._gee_end_date)
        optical_settings_v.addLayout(dates_row)

        process_row = QHBoxLayout()
        process_row.addWidget(QLabel(tr("Maximum cloud cover (%):")))
        self._gee_cloud_spin = QSpinBox()
        self._gee_cloud_spin.setRange(0, 100)
        self._gee_cloud_spin.setValue(20)
        process_row.addWidget(self._gee_cloud_spin)
        process_row.addWidget(QLabel(tr("Composite:")))
        self._gee_composite = QComboBox()
        self._gee_composite.addItem(tr("Median (recommended)"), "median")
        self._gee_composite.addItem(tr("Mean"), "mean")
        self._gee_composite.addItem(tr("Maximum"), "max")
        self._gee_composite.addItem(tr("Minimum"), "min")
        process_row.addWidget(self._gee_composite, stretch=1)
        self._index_options = QWidget()
        process_row.setContentsMargins(0, 0, 0, 0)
        self._index_options.setLayout(process_row)
        optical_settings_v.addWidget(self._index_options)
        self._gee_optical_settings = optical_settings
        v.addWidget(optical_settings)

        output_grp = QGroupBox(tr("4. Output Settings"))
        output_v = QVBoxLayout(output_grp)
        folder_row = QHBoxLayout()
        folder_row.addWidget(QLabel(tr("Output folder:")))
        self._gee_output_dir = QLineEdit(os.path.join(self._output_dir, "gee_environment"))
        self._gee_output_dir.textChanged.connect(self._update_gee_ready_state)
        folder_row.addWidget(self._gee_output_dir, stretch=1)
        folder_btn = QPushButton("...")
        folder_btn.setMaximumWidth(30)
        folder_btn.clicked.connect(self._browse_gee_output_dir)
        folder_row.addWidget(folder_btn)
        output_v.addLayout(folder_row)

        grid_row = QHBoxLayout()
        grid_row.addWidget(QLabel(tr("Resolution (m):")))
        self._gee_resolution = QSpinBox()
        self._gee_resolution.setRange(10, 10000)
        self._gee_resolution.setValue(30)
        self._gee_resolution.setSuffix(" m")
        grid_row.addWidget(self._gee_resolution)
        grid_row.addWidget(QLabel(tr("Output CRS:")))
        self._gee_crs = QComboBox()
        from qgis.core import QgsCoordinateReferenceSystem

        for code in (
            4326,
            5179,
            5186,
            32652,
            32651,
            3857,
            5181,
            5182,
            5183,
            5184,
            5185,
            5187,
            5188,
            5174,
            5178,
        ):
            authid = f"EPSG:{code}"
            crs = QgsCoordinateReferenceSystem(authid)
            if crs.isValid():
                self._gee_crs.addItem(f"{authid} — {crs.description()}", authid)
        project_crs = QgsProject.instance().crs().authid()
        if project_crs and self._gee_crs.findData(project_crs) < 0:
            self._gee_crs.addItem(tr("Project CRS ({crs})").format(crs=project_crs), project_crs)
        grid_row.addWidget(self._gee_crs, stretch=1)
        crs_btn = QPushButton(tr("Select CRS..."))
        crs_btn.clicked.connect(self._select_gee_crs)
        grid_row.addWidget(crs_btn)
        output_v.addLayout(grid_row)
        v.addWidget(output_grp)

        self._gee_download_btn = QPushButton(tr("Download selected environmental data"))
        self._gee_download_btn.setMinimumHeight(34)
        self._gee_download_btn.setEnabled(False)
        self._gee_download_btn.setToolTip(
            tooltip(
                tr(
                    "Download one GeoTIFF per selected variable and add completed "
                    "layers to QGIS and the Data tab."
                )
            )
        )
        self._gee_download_backend_ready = True
        self._gee_download_worker = None
        self._gee_downloading = False
        self._gee_download_btn.clicked.connect(self._on_gee_download_clicked)
        self._gee_stop_btn = QPushButton(tr("Stop download"))
        self._gee_stop_btn.setMinimumHeight(34)
        self._gee_stop_btn.setEnabled(False)
        self._gee_stop_btn.clicked.connect(self._on_gee_stop_clicked)
        download_row = QHBoxLayout()
        download_row.addWidget(self._gee_download_btn, 1)
        download_row.addWidget(self._gee_stop_btn, 1)
        v.addLayout(download_row)

        self._gee_progress = QProgressBar()
        self._gee_progress.setRange(0, 100)
        self._gee_progress.setValue(0)
        v.addWidget(self._gee_progress)
        self._gee_status = QLabel(tr("Connect Earth Engine to begin."))
        self._gee_status.setWordWrap(True)
        self._gee_status.setStyleSheet("color: gray;")
        v.addWidget(self._gee_status)

        self._update_gee_region_controls()
        self._update_gee_optical_controls()
        v.addStretch()

    def _on_gee_connect_clicked(self):
        """Authenticate the current Google user and validate the EE project."""
        project_id = self._gee_project_edit.text().strip()
        if not project_id:
            QMessageBox.warning(self, tr("Google Earth Engine"), tr("Enter a Cloud project ID."))
            return

        from ..core.venv_manager import ensure_venv_packages_available

        ensure_venv_packages_available()
        try:
            import ee  # noqa: F401
        except ImportError:
            QMessageBox.warning(
                self,
                tr("Google Earth Engine"),
                tr(
                    "The Earth Engine API is not installed. Open QMaxent "
                    "Dependencies and run Install / Update Dependencies."
                ),
            )
            return

        QgsSettings().setValue("QMaxent/geeProjectId", project_id)
        self._gee_connect_btn.setEnabled(False)
        self._gee_project_edit.setEnabled(False)
        self._gee_connection_status.setText(tr("Starting authentication..."))
        self._gee_connection_status.setStyleSheet("color: #7A6A2A;")

        from ..workers.gee_auth_worker import GeeAuthWorker

        worker = self._gee_auth_worker = GeeAuthWorker(project_id, parent=QgsApplication.instance())
        worker.status.connect(self._auth_status)
        worker.result.connect(self._on_gee_auth_finished)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _auth_status(self, message):
        self._gee_connection_status.setText(tr(message))

    def _project_changed(self):
        if self._gee_connected:
            self._gee_connected = False
            self._gee_connection_status.setText(tr("Not connected."))
        self._update_gee_ready_state()

    def _on_gee_auth_finished(self, success: bool, message: str):
        self._gee_auth_worker = None
        self._gee_connect_btn.setEnabled(True)
        self._gee_project_edit.setEnabled(True)
        self._gee_connected = success
        if success:
            self._gee_connection_status.setText(tr("Earth Engine connected."))
            self._gee_connection_status.setStyleSheet("color: #0F6E56; font-weight: bold;")
            self._gee_connect_btn.setText(tr("Reconnect"))
            self._gee_status.setText(tr("Select a region and variables to download."))
        else:
            short = message.split("\n", 1)[0]
            self._gee_connection_status.setText(
                tr("Connection failed: {error}").format(error=tr(short))
            )
            self._gee_connection_status.setStyleSheet("color: #B23A2A;")
        self._update_gee_ready_state()

    def _select_gee_crs(self):
        from qgis.core import QgsCoordinateReferenceSystem
        from qgis.gui import QgsProjectionSelectionDialog

        dialog = QgsProjectionSelectionDialog(self)
        dialog.setCrs(QgsCoordinateReferenceSystem(self._gee_crs.currentData()))
        if dialog.exec() and dialog.crs().isValid():
            crs = dialog.crs()
            value = crs.authid() if crs.authid().startswith("EPSG:") else crs.toWkt()
            index = self._gee_crs.findData(value)
            if index < 0:
                self._gee_crs.addItem(
                    f"{crs.authid() or tr('Custom CRS')} — {crs.description()}", value
                )
                index = self._gee_crs.count() - 1
            self._gee_crs.setCurrentIndex(index)

    def _browse_gee_output_dir(self):
        start = self._gee_output_dir.text().strip() or self._output_dir
        path = QFileDialog.getExistingDirectory(self, tr("Select GEE output folder"), start)
        if path:
            self._gee_output_dir.setText(path)

    def _gee_region_geojson(self) -> dict:
        """Return the selected QGIS AOI as WGS84 GeoJSON for Earth Engine."""
        from qgis.core import (
            QgsCoordinateReferenceSystem,
            QgsCoordinateTransform,
            QgsGeometry,
        )

        mode = self._gee_region_source.currentData()
        if mode == "canvas":
            geometry = QgsGeometry.fromRect(self._iface.mapCanvas().extent())
            source_crs = self._iface.mapCanvas().mapSettings().destinationCrs()
        else:
            layer = self._gee_region_layer.currentLayer()
            if layer is None or not layer.isValid():
                raise ValueError(tr("Select a polygon layer."))
            features = (
                layer.selectedFeatures() if mode == "selection" else list(layer.getFeatures())
            )
            geometries = [
                QgsGeometry(f.geometry())
                for f in features
                if f.hasGeometry() and not f.geometry().isEmpty()
            ]
            if not geometries:
                raise ValueError(tr("The selected region contains no polygon geometry."))
            geometry = QgsGeometry.unaryUnion(geometries)
            source_crs = layer.crs()

        wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")
        if not source_crs.isValid():
            raise ValueError(tr("The selected region has no valid CRS."))
        if source_crs != wgs84:
            geometry.transform(QgsCoordinateTransform(source_crs, wgs84, QgsProject.instance()))
        if geometry.isEmpty() or geometry.area() <= 0 or not geometry.isGeosValid():
            raise ValueError(tr("The selected region is empty."))
        return json.loads(geometry.asJson(8))

    def _on_gee_download_clicked(self):
        """Validate UI state and start direct EE GeoTIFF downloads."""
        if self._gee_downloading:
            return False
        if not self._gee_connected:
            QMessageBox.warning(self, tr("Google Earth Engine"), tr("Connect Earth Engine first."))
            return False
        try:
            region_geojson = self._gee_region_geojson()
        except Exception as exc:
            QMessageBox.warning(self, tr("Google Earth Engine"), str(exc))
            return False

        variables = [
            name for name, checkbox in self._gee_variable_checks.items() if checkbox.isChecked()
        ]
        output_dir = self._gee_output_dir.text().strip()
        from ..workers.gee_download_worker import output_filename

        sensor = self._gee_sensor.currentData()
        existing = [
            os.path.join(output_dir, output_filename(name, sensor))
            for name in variables
            if os.path.exists(os.path.join(output_dir, output_filename(name, sensor)))
        ]
        if not variables or not output_dir:
            return False
        if (
            set(variables) & {"ndvi", "evi", "ndwi", "nbr", "dynamic_world"}
            and self._gee_start_date.date() > self._gee_end_date.date()
        ):
            self._gee_status.setText(tr("Start date must not be after end date."))
            return False
        loaded = {
            os.path.normcase(os.path.realpath(layer.source().split("|")[0]))
            for layer in QgsProject.instance().mapLayers().values()
            if isinstance(layer, QgsRasterLayer)
        }
        if any(os.path.normcase(os.path.realpath(path)) in loaded for path in existing):
            self._gee_status.setText(
                tr("Remove the existing output layers from QGIS or choose another folder.")
            )
            return False
        if existing:
            answer = QMessageBox.question(
                self,
                tr("Overwrite existing files?"),
                tr("{n} output file(s) already exist and will be replaced.").format(
                    n=len(existing)
                ),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return False

        config = {
            "project_id": self._gee_project_edit.text().strip(),
            "region_geojson": region_geojson,
            "variables": variables,
            "sensor": sensor,
            "start_date": self._gee_start_date.date().toString("yyyy-MM-dd"),
            "end_date": self._gee_end_date.date().addDays(1).toString("yyyy-MM-dd"),
            "cloud": self._gee_cloud_spin.value(),
            "composite": self._gee_composite.currentData(),
            "output_dir": output_dir,
            "scale": self._gee_resolution.value(),
            "crs": self._gee_crs.currentData(),
        }

        self._gee_downloading = True
        self._gee_download_btn.setEnabled(False)
        self._gee_stop_btn.setEnabled(True)
        self._gee_status.setStyleSheet("color: gray;")
        self._gee_progress.setValue(0)
        self._gee_status.setText(tr("Starting download..."))
        try:
            from ..workers.gee_download_worker import GeeDownloadWorker

            worker = self._gee_download_worker = GeeDownloadWorker(
                config, parent=QgsApplication.instance()
            )
            worker.progress.connect(self._on_gee_download_progress)
            worker.result.connect(self._on_gee_download_finished)
            worker.finished.connect(worker.deleteLater)
            self._gee_connect_btn.setEnabled(False)
            self._gee_project_edit.setEnabled(False)
            worker.start()
        except Exception as exc:
            self._gee_download_worker = None
            self._gee_downloading = False
            self._gee_connect_btn.setEnabled(True)
            self._gee_project_edit.setEnabled(True)
            self._gee_stop_btn.setEnabled(False)
            self._gee_status.setText(str(exc))
            self._update_gee_ready_state()
            return False
        return True

    def _on_gee_stop_clicked(self):
        if self._gee_downloading and self._gee_download_worker:
            self._gee_download_worker.cancel()
            self._gee_stop_btn.setEnabled(False)
            self._gee_status.setText(tr("Stopping download..."))

    def _on_gee_download_progress(self, percent: int, message: str):
        self._gee_progress.setValue(percent)
        if self._gee_stop_btn.isEnabled():
            self._gee_status.setText(tr(message))

    def _on_gee_download_finished(self, success: bool, paths: list, message: str):
        self._gee_download_worker = None
        self._gee_downloading = False
        self._gee_connect_btn.setEnabled(True)
        self._gee_project_edit.setEnabled(True)
        self._gee_stop_btn.setEnabled(False)
        loaded_count = self._load_outputs(paths)
        if success:
            self._gee_progress.setValue(100)
            self._gee_status.setText(
                tr("Downloaded {n} GeoTIFF file(s); loaded {loaded} into QGIS.").format(
                    n=len(paths), loaded=loaded_count
                )
            )
        elif message == "Download cancelled.":
            self._gee_status.setText(tr("Download cancelled."))
            self._gee_status.setStyleSheet("color: gray;")
        else:
            short = message.split("\n", 1)[0]
            self._gee_status.setText(tr("Download failed: {error}").format(error=short))
            self._gee_status.setStyleSheet("color: #B23A2A;")
        self._update_gee_ready_state()

    def _update_gee_optical_controls(self):
        enabled = any(
            self._gee_variable_checks[key].isChecked() for key in ("ndvi", "evi", "ndwi", "nbr")
        )
        self._gee_optical_settings.setEnabled(
            enabled or self._gee_variable_checks["dynamic_world"].isChecked()
        )
        self._index_options.setEnabled(enabled)
        self._update_gee_ready_state()

    def _update_gee_ready_state(self, *_args):
        """Gate download controls on authentication and valid selections."""
        if not hasattr(self, "_gee_download_btn"):
            return
        has_variables = any(cb.isChecked() for cb in self._gee_variable_checks.values())
        has_output = bool(self._gee_output_dir.text().strip())
        mode = self._gee_region_source.currentData()
        has_region = mode == "canvas"
        if mode in ("layer", "selection"):
            layer = (
                self._gee_region_layer.currentLayer()
                if hasattr(self._gee_region_layer, "currentLayer")
                else None
            )
            has_region = layer is not None
            if mode == "selection" and layer is not None:
                has_region = layer.selectedFeatureCount() > 0
        # The button is ready once authentication and inputs are valid. The
        # actual GeoTIFF transfer handler is implemented independently.
        self._gee_download_btn.setEnabled(
            self._gee_download_backend_ready
            and self._gee_connected
            and has_variables
            and has_output
            and has_region
            and not self._gee_downloading
        )

    def _update_gee_region_controls(self):
        """Enable the polygon selector only for layer-based AOI modes."""
        mode = self._gee_region_source.currentData()
        needs_layer = mode in ("layer", "selection")
        self._gee_region_layer_lbl.setEnabled(needs_layer)
        self._gee_region_layer.setEnabled(needs_layer)
        self._update_gee_region_summary()

    def _on_gee_region_layer_changed(self, layer):
        if self._region_selection is not None:
            try:
                self._region_selection.selectionChanged.disconnect(self._update_gee_region_summary)
            except (TypeError, RuntimeError):
                pass
        self._region_selection = layer
        if layer is not None:
            layer.selectionChanged.connect(self._update_gee_region_summary)
        self._update_gee_region_summary()

    def _update_gee_region_summary(self, *_args):
        """Describe the currently selected AOI without making a GEE request."""
        mode = self._gee_region_source.currentData()
        if mode == "canvas":
            try:
                extent = self._iface.mapCanvas().extent()
                text = tr("Current map extent: {width:.3f} × {height:.3f} map units").format(
                    width=extent.width(), height=extent.height()
                )
            except Exception:
                text = tr("The current map canvas extent will be used.")
        else:
            layer = (
                self._gee_region_layer.currentLayer()
                if hasattr(self._gee_region_layer, "currentLayer")
                else None
            )
            if layer is None:
                text = tr("Select a polygon layer.")
            elif mode == "selection":
                text = tr("Selected features: {n}").format(n=layer.selectedFeatureCount())
            else:
                text = tr("Layer boundary: {name}").format(name=layer.name())
        self._gee_region_summary.setText(text)
        self._update_gee_ready_state()
