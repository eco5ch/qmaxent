"""Local environmental data tools."""

import math
import os
import re

from qgis.core import (
    QgsApplication,
    QgsMapLayerProxyModel,
    QgsProject,
    QgsRasterLayer,
    QgsVectorLayer,
)
from qgis.gui import QgsMapLayerComboBox
from qgis.PyQt.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from ..i18n import tr
from .gbif_tab import GbifTab
from .geoai_tab import GeoAITab


class EnvironmentTabs(QTabWidget):
    def __init__(self, dock, iface, directory, gee):
        super().__init__(dock)
        self._directory = directory
        self._add_raster_item = dock._add_raster_item
        self.setUsesScrollButtons(True)
        self.gbif = GbifTab(iface, directory, dock)
        self.geoai = GeoAITab(directory, self)
        self.addTab(gee, tr("① GEE-based"))
        self.addTab(self.gbif, tr("② GBIF Download"))
        self.addTab(
            self._build_topographic_map_tab(), tr("③ Digital Topographic Map (1:5,000)-based")
        )
        self.addTab(
            self._build_local_remote_sensing_tab(), tr("④ Satellite / Land-cover Derivatives")
        )
        self.addTab(self.geoai, "⑤ GeoAI")

    def shutdown(self):
        if self.gbif._worker:
            self.gbif._worker.cancel()
        self.geoai._cancel()

    def _build_local_remote_sensing_tab(self) -> QWidget:
        """Build local satellite-index and land-cover proximity tools."""
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(10)

        spectral_grp = QGroupBox(tr("1. Spectral Indices from Satellite Image"))
        spectral_v = QVBoxLayout(spectral_grp)
        input_row = QHBoxLayout()
        self._local_satellite_path = QLineEdit()
        self._local_satellite_path.setPlaceholderText(tr("Select a multiband raster"))
        input_row.addWidget(self._local_satellite_path, stretch=1)
        browse = QPushButton(tr("Browse"))
        browse.clicked.connect(self._browse_local_satellite)
        input_row.addWidget(browse)
        spectral_v.addLayout(input_row)
        platform_row = QHBoxLayout()
        platform_row.addWidget(QLabel(tr("Satellite:")))
        self._local_satellite_platform = QComboBox()
        self._local_satellite_platform.addItem("Sentinel-2", "sentinel2")
        self._local_satellite_platform.addItem("Landsat 8/9", "landsat89")
        self._local_satellite_platform.addItem("KOMPSAT-3", "kompsat3")
        self._local_satellite_platform.currentIndexChanged.connect(
            self._update_local_satellite_controls
        )
        platform_row.addWidget(self._local_satellite_platform, stretch=1)
        spectral_v.addLayout(platform_row)
        self._local_band_note = QLabel("")
        self._local_band_note.setWordWrap(True)
        self._local_band_note.setStyleSheet("color: gray; font-size: 11px;")
        spectral_v.addWidget(self._local_band_note)
        indices_grid = QGridLayout()
        self._local_index_checks = {}
        for index, (key, label, checked) in enumerate(
            (
                ("ndvi", "NDVI", True),
                ("gndvi", "GNDVI", False),
                ("ndwi", "NDWI (McFeeters)", False),
                ("ndmi", "NDWI / NDMI (Gao)", False),
                ("ndbi", "NDBI", False),
                ("savi", "SAVI", False),
                ("bai", "BAI", False),
                ("nbr", "NBR", False),
            )
        ):
            checkbox = QCheckBox(label)
            checkbox.setChecked(checked)
            self._local_index_checks[key] = checkbox
            indices_grid.addWidget(checkbox, index // 2, index % 2)
        spectral_v.addLayout(indices_grid)
        self._local_spectral_run = QPushButton(tr("Create selected spectral indices"))
        self._local_spectral_run.clicked.connect(self._run_local_spectral_indices)
        spectral_v.addWidget(self._local_spectral_run)
        v.addWidget(spectral_grp)

        proximity_grp = QGroupBox(tr("2. Proximity from Land-cover Map"))
        proximity_v = QVBoxLayout(proximity_grp)
        lc_file_row = QHBoxLayout()
        self._local_landcover_path = QLineEdit()
        self._local_landcover_path.setPlaceholderText(tr("Select a categorical land-cover raster"))
        lc_file_row.addWidget(self._local_landcover_path, stretch=1)
        browse_lc = QPushButton(tr("Browse"))
        browse_lc.clicked.connect(self._browse_local_landcover)
        lc_file_row.addWidget(browse_lc)
        proximity_v.addLayout(lc_file_row)
        lc_value_row = QHBoxLayout()
        lc_value_row.addWidget(QLabel(tr("Raster band:")))
        self._local_landcover_band = QSpinBox()
        self._local_landcover_band.setRange(1, 1)
        lc_value_row.addWidget(self._local_landcover_band)
        lc_value_row.addWidget(QLabel(tr("Target class value:")))
        self._local_landcover_value = QDoubleSpinBox()
        self._local_landcover_value.setDecimals(6)
        self._local_landcover_value.setRange(-1000000000, 1000000000)
        self._local_landcover_value.setValue(1)
        lc_value_row.addWidget(self._local_landcover_value, stretch=1)
        proximity_v.addLayout(lc_value_row)
        self._local_proximity_run = QPushButton(tr("Create proximity raster"))
        self._local_proximity_run.clicked.connect(self._run_local_landcover_proximity)
        proximity_v.addWidget(self._local_proximity_run)
        v.addWidget(proximity_grp)

        output_grp = QGroupBox(tr("3. Output Folder"))
        output_row = QHBoxLayout(output_grp)
        self._local_derivative_output = QLineEdit(self._directory)
        output_row.addWidget(self._local_derivative_output, stretch=1)
        browse_output = QPushButton(tr("Browse"))
        browse_output.clicked.connect(self._browse_local_derivative_output)
        output_row.addWidget(browse_output)
        v.addWidget(output_grp)
        self._local_derivative_status = QLabel("")
        self._local_derivative_status.setWordWrap(True)
        v.addWidget(self._local_derivative_status)
        self._local_landcover_layer = None
        self._update_local_satellite_controls()
        v.addStretch()
        return w

    def _browse_local_satellite(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Select multiband satellite raster"),
            "",
            tr("Raster files (*.tif *.tiff *.img *.vrt);;All files (*.*)"),
        )
        if path:
            self._local_satellite_path.setText(path)

    def _browse_local_landcover(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Select categorical land-cover raster"),
            "",
            tr("Raster files (*.tif *.tiff *.img *.vrt);;All files (*.*)"),
        )
        if not path:
            return
        layer = QgsRasterLayer(path, os.path.basename(path))
        if not layer.isValid():
            QMessageBox.warning(self, tr("Land-cover proximity"), tr("Invalid raster layer."))
            return
        self._local_landcover_path.setText(path)
        self._local_landcover_layer = layer
        self._local_landcover_band.setRange(1, max(1, layer.bandCount()))

    def _browse_local_derivative_output(self):
        path = QFileDialog.getExistingDirectory(
            self,
            tr("Select output folder"),
            self._local_derivative_output.text().strip() or self._directory,
        )
        if path:
            self._local_derivative_output.setText(path)

    def _update_local_satellite_controls(self, *_args):
        platform = self._local_satellite_platform.currentData()
        notes = {
            "sentinel2": "Sentinel-2: B2 Blue, B3 Green, B4 Red, B8 NIR, B11 SWIR1, B12 SWIR2",
            "landsat89": "Landsat 8/9: B2 Blue, B3 Green, B4 Red, B5 NIR, B6 SWIR1, B7 SWIR2",
            "kompsat3": "KOMPSAT-3 standard stack: B1 Blue, B2 Green, B3 Red, B4 NIR (no SWIR)",
        }
        self._local_band_note.setText(notes[platform])
        has_swir = platform != "kompsat3"
        for key in ("ndmi", "ndbi", "nbr"):
            self._local_index_checks[key].setEnabled(has_swir)
            if not has_swir:
                self._local_index_checks[key].setChecked(False)

    def _run_local_spectral_indices(self):
        from qgis.analysis import QgsRasterCalculator, QgsRasterCalculatorEntry

        path = self._local_satellite_path.text().strip()
        raster = QgsRasterLayer(path, os.path.basename(path))
        if not raster.isValid():
            QMessageBox.warning(
                self, tr("Spectral indices"), tr("Select a valid multiband raster.")
            )
            return
        platform = self._local_satellite_platform.currentData()
        mappings = {
            "sentinel2": (
                {"blue": 2, "green": 3, "red": 4, "nir": 8, "swir1": 11, "swir2": 12},
                0.0001,
                0.0,
            ),
            "landsat89": (
                {"blue": 2, "green": 3, "red": 4, "nir": 5, "swir1": 6, "swir2": 7},
                0.0000275,
                -0.2,
            ),
            "kompsat3": ({"blue": 1, "green": 2, "red": 3, "nir": 4}, 1.0, 0.0),
        }
        bands, scale, offset = mappings[platform]
        selected = [
            key
            for key, checkbox in self._local_index_checks.items()
            if checkbox.isEnabled() and checkbox.isChecked()
        ]
        if not selected:
            QMessageBox.warning(self, tr("Spectral indices"), tr("Select at least one index."))
            return
        required = max(bands.values())
        if raster.bandCount() < required:
            QMessageBox.warning(
                self,
                tr("Spectral indices"),
                tr(
                    "The raster has {actual} band(s), but {required} are required for {platform}."
                ).format(
                    actual=raster.bandCount(),
                    required=required,
                    platform=self._local_satellite_platform.currentText(),
                ),
            )
            return
        entries = []
        references = {}
        for name, band in bands.items():
            entry = QgsRasterCalculatorEntry()
            entry.ref = name
            entry.raster = raster
            entry.bandNumber = band
            entries.append(entry)
            references[name] = f'("{name}" * {scale:.10g} + {offset:.10g})'
        b = references
        formulas = {
            "ndvi": f"({b['nir']}-{b['red']})/({b['nir']}+{b['red']})",
            "gndvi": f"({b['nir']}-{b['green']})/({b['nir']}+{b['green']})",
            "ndwi": f"({b['green']}-{b['nir']})/({b['green']}+{b['nir']})",
            "savi": f"1.5*({b['nir']}-{b['red']})/({b['nir']}+{b['red']}+0.5)",
            "bai": f"1/((0.1-{b['red']})^2+(0.06-{b['nir']})^2)",
        }
        if "swir1" in b:
            formulas["ndmi"] = f"({b['nir']}-{b['swir1']})/({b['nir']}+{b['swir1']})"
            formulas["ndbi"] = f"({b['swir1']}-{b['nir']})/({b['swir1']}+{b['nir']})"
            formulas["nbr"] = f"({b['nir']}-{b['swir2']})/({b['nir']}+{b['swir2']})"
        output_dir = self._local_derivative_output.text().strip()
        os.makedirs(output_dir, exist_ok=True)
        created = []
        for key in selected:
            output = os.path.join(output_dir, f"{key}.tif")
            try:
                calculator = QgsRasterCalculator(
                    formulas[key],
                    output,
                    "GTiff",
                    raster.extent(),
                    raster.width(),
                    raster.height(),
                    entries,
                    QgsProject.instance().transformContext(),
                )
            except TypeError:
                calculator = QgsRasterCalculator(
                    formulas[key],
                    output,
                    "GTiff",
                    raster.extent(),
                    raster.width(),
                    raster.height(),
                    entries,
                )
            if calculator.processCalculation() != QgsRasterCalculator.Success:
                QMessageBox.warning(
                    self,
                    tr("Spectral indices"),
                    tr("Failed to create {name}.").format(name=key.upper()),
                )
                continue
            layer = QgsRasterLayer(output, key.upper())
            if layer.isValid():
                QgsProject.instance().addMapLayer(layer)
                self._add_raster_item(layer.name(), layer.id(), False)
                created.append(output)
        self._local_derivative_status.setText(
            tr("Created {n} spectral index raster(s).").format(n=len(created))
        )

    def _run_local_landcover_proximity(self):
        import processing
        from qgis.core import QgsProcessingFeedback

        layer = self._local_landcover_layer
        value = self._local_landcover_value.value()
        band = self._local_landcover_band.value()
        if layer is None or not layer.isValid():
            QMessageBox.warning(
                self,
                tr("Land-cover proximity"),
                tr("Select a valid categorical land-cover raster."),
            )
            return
        if layer.crs().isGeographic():
            QMessageBox.warning(
                self,
                tr("Land-cover proximity"),
                tr("Use a projected land-cover raster so proximity is calculated in metres."),
            )
            return
        output_dir = self._local_derivative_output.text().strip()
        os.makedirs(output_dir, exist_ok=True)
        value_text = f"{value:g}"
        safe_value = re.sub(r"[^A-Za-z0-9_-]+", "_", value_text).strip("_") or "class"
        proximity_path = os.path.join(output_dir, f"landcover_{safe_value}_proximity.tif")
        feedback = QgsProcessingFeedback()
        try:
            processing.run(
                "gdal:proximity",
                {
                    "INPUT": layer.source(),
                    "BAND": band,
                    "VALUES": value_text,
                    "UNITS": 0,
                    "MAX_DISTANCE": 0,
                    "REPLACE": 0,
                    "NODATA": 0,
                    "OPTIONS": "",
                    "DATA_TYPE": 5,
                    "OUTPUT": proximity_path,
                },
                feedback=feedback,
            )
            result_layer = QgsRasterLayer(proximity_path, f"Proximity_{value}")
            if not result_layer.isValid():
                raise RuntimeError(tr("The proximity raster could not be loaded."))
            QgsProject.instance().addMapLayer(result_layer)
            self._add_raster_item(result_layer.name(), result_layer.id(), False)
            self._local_derivative_status.setText(
                tr("Proximity raster created: {path}").format(path=proximity_path)
            )
        except Exception as exc:
            self._local_derivative_status.setText(
                tr("Derivative creation failed: {error}").format(error=exc)
            )
            QMessageBox.critical(self, tr("Land-cover proximity"), str(exc))

    def _build_topographic_map_tab(self) -> QWidget:
        """Build inputs for deriving variables from digital topographic maps."""
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(8, 8, 8, 8)
        v.setSpacing(10)

        intro = QLabel(
            tr(
                "Select vector layers from a digital topographic map, then choose "
                "the raster environmental variables to derive."
            )
        )
        intro.setWordWrap(True)
        intro.setStyleSheet("color: #555; padding: 2px;")
        v.addWidget(intro)

        source_grp = QGroupBox(tr("1. Topographic Map Source Layers"))
        source_v = QVBoxLayout(source_grp)
        self._topo_layer_combos = {}

        file_row = QHBoxLayout()
        file_row.addWidget(QLabel(tr("Digital topographic map (1:5,000):")))
        self._topo_source_file = QLineEdit()
        self._topo_source_file.setPlaceholderText(tr("Select a DXF or SHP file"))
        self._topo_source_file.editingFinished.connect(self._load_topographic_contours)
        file_row.addWidget(self._topo_source_file, stretch=1)
        source_browse = QPushButton("...")
        source_browse.setMaximumWidth(30)
        source_browse.clicked.connect(self._browse_topographic_source)
        file_row.addWidget(source_browse)
        source_v.addLayout(file_row)

        self._topo_source_status = QLabel(
            tr(
                "DXF: features where Layer contains 711 are selected automatically. "
                "SHP: F711-named contour files are recognized automatically."
            )
        )
        self._topo_source_status.setWordWrap(True)
        self._topo_source_status.setStyleSheet("color: gray; font-size: 11px;")
        source_v.addWidget(self._topo_source_status)

        def add_layer_row(key, label, layer_filter):
            row = QHBoxLayout()
            row.addWidget(QLabel(label))
            try:
                combo = QgsMapLayerComboBox()
                combo.setAllowEmptyLayer(True)
                combo.setFilters(layer_filter)
            except Exception:
                combo = QComboBox()
            row.addWidget(combo, stretch=1)
            source_v.addLayout(row)
            self._topo_layer_combos[key] = combo

        add_layer_row("contours", tr("Contour lines:"), QgsMapLayerProxyModel.LineLayer)
        elevation_row = QHBoxLayout()
        elevation_row.addWidget(QLabel(tr("Elevation values:")))
        self._topo_elevation_status = QLabel(tr("Not detected."))
        self._topo_elevation_status.setWordWrap(True)
        self._topo_elevation_status.setStyleSheet("color: gray;")
        elevation_row.addWidget(self._topo_elevation_status, stretch=1)
        source_v.addLayout(elevation_row)
        contour_combo = self._topo_layer_combos.get("contours")
        if contour_combo is not None and hasattr(contour_combo, "layerChanged"):
            contour_combo.layerChanged.connect(self._on_topo_contour_layer_changed)
            self._on_topo_contour_layer_changed(contour_combo.currentLayer())
        v.addWidget(source_grp)

        variables_grp = QGroupBox(tr("3. DEM-derived Environmental Variables"))
        variables_v = QVBoxLayout(variables_grp)
        self._topo_variable_checks = {}
        self._topo_dem_check = QCheckBox(tr("Elevation (DEM) — always generated"))
        self._topo_dem_check.setChecked(True)
        self._topo_dem_check.setEnabled(False)
        variables_v.addWidget(self._topo_dem_check)
        for key, label, checked in (
            ("slope", tr("Slope from DEM"), True),
            ("aspect", tr("Aspect from DEM"), False),
            ("twi", tr("Topographic Wetness Index (TWI)"), False),
        ):
            checkbox = QCheckBox(label)
            checkbox.setChecked(checked)
            self._topo_variable_checks[key] = checkbox
            variables_v.addWidget(checkbox)
        self._topo_saga_status = QLabel(self._detect_saga_twi_status())
        self._topo_saga_status.setWordWrap(True)
        self._topo_saga_status.setStyleSheet("color: gray; font-size: 11px;")
        variables_v.addWidget(self._topo_saga_status)

        output_grp = QGroupBox(tr("2. Output Grid"))
        output_v = QVBoxLayout(output_grp)
        cell_row = QHBoxLayout()
        cell_row.addWidget(QLabel(tr("Cell size (m):")))
        self._topo_cell_size = QDoubleSpinBox()
        self._topo_cell_size.setRange(0.1, 10000.0)
        self._topo_cell_size.setValue(5.0)
        self._topo_cell_size.setDecimals(1)
        cell_row.addWidget(self._topo_cell_size)
        cell_row.addWidget(QLabel(tr("Interpolation:")))
        self._topo_interpolation = QComboBox()
        self._topo_interpolation.addItem(tr("TIN (recommended)"), "tin")
        self._topo_interpolation.addItem(tr("IDW"), "idw")
        cell_row.addWidget(self._topo_interpolation, stretch=1)
        output_v.addLayout(cell_row)

        folder_row = QHBoxLayout()
        folder_row.addWidget(QLabel(tr("Output folder:")))
        self._topo_output_dir = QLineEdit(os.path.join(self._directory, "topographic_environment"))
        folder_row.addWidget(self._topo_output_dir, stretch=1)
        browse = QPushButton("...")
        browse.setMaximumWidth(30)
        browse.clicked.connect(self._browse_topo_output_dir)
        folder_row.addWidget(browse)
        output_v.addLayout(folder_row)
        v.addWidget(output_grp)
        v.addWidget(variables_grp)

        self._topo_extract_btn = QPushButton(tr("Extract topographic variables"))
        self._topo_extract_btn.setMinimumHeight(34)
        self._topo_extract_btn.setEnabled(False)
        self._topo_extract_btn.clicked.connect(self._extract_topographic_variables)
        v.addWidget(self._topo_extract_btn)
        self._topo_status = QLabel(tr("Configure source layers and derivation fields."))
        self._topo_status.setWordWrap(True)
        self._topo_status.setStyleSheet("color: gray;")
        v.addWidget(self._topo_status)
        v.addStretch()
        return w

    def _browse_topographic_source(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Select digital topographic map (1:5,000)"),
            "",
            tr("Digital topographic maps (*.dxf *.shp);;DXF files (*.dxf);;Shapefiles (*.shp)"),
        )
        if path:
            self._topo_source_file.setText(path)
            self._load_topographic_contours()

    def _load_topographic_contours(self):
        """Load an F711 contour layer from a selected 1:5,000 map file."""
        path = self._topo_source_file.text().strip()
        if not path:
            return
        if not os.path.isfile(path):
            self._topo_source_status.setText(tr("The selected file does not exist."))
            self._topo_source_status.setStyleSheet("color: #B23A2A;")
            return

        suffix = os.path.splitext(path)[1].lower()
        if suffix not in (".dxf", ".shp"):
            self._topo_source_status.setText(tr("Select a DXF or SHP file."))
            self._topo_source_status.setStyleSheet("color: #B23A2A;")
            return

        base_name = os.path.splitext(os.path.basename(path))[0]
        layer = QgsVectorLayer(path, f"{base_name}_F711_contours", "ogr")
        if not layer.isValid():
            self._topo_source_status.setText(tr("Could not open the selected topographic map."))
            self._topo_source_status.setStyleSheet("color: #B23A2A;")
            return

        # Korean 1:5,000 digital maps conventionally encode contours as
        # F711... layers. DXF exposes this code through its Layer attribute;
        # some converted SHPs retain the same field, while others carry it in
        # the filename only.
        layer_field = next(
            (field.name() for field in layer.fields() if field.name().lower() == "layer"), None
        )
        filtered = False
        if layer_field:
            expression = f"\"{layer_field}\" LIKE '%711%'"
            if layer.setSubsetString(expression):
                filtered = True
                if layer.featureCount() == 0:
                    self._topo_source_status.setText(
                        tr("No contour features matched Layer LIKE '%711%'.")
                    )
                    self._topo_source_status.setStyleSheet("color: #B23A2A;")
                    return
        elif "711" not in base_name:
            self._topo_source_status.setText(
                tr(
                    "No Layer field was found and the SHP filename does not "
                    "contain F711. Select the contour layer manually below."
                )
            )
            self._topo_source_status.setStyleSheet("color: #B23A2A;")
            return

        QgsProject.instance().addMapLayer(layer)
        contour_combo = self._topo_layer_combos.get("contours")
        if contour_combo is not None and hasattr(contour_combo, "setLayer"):
            contour_combo.setLayer(layer)
        count = layer.featureCount()
        if filtered:
            message = tr("Loaded {n} contour feature(s) using Layer LIKE '%711%'.").format(n=count)
        else:
            message = tr("Loaded F711 contour layer: {name} ({n} features)").format(
                name=base_name, n=count
            )
        self._topo_source_status.setText(message)
        self._topo_source_status.setStyleSheet("color: #0F6E56; font-weight: bold;")

    def _on_topo_contour_layer_changed(self, layer):
        """Detect whether contour elevations come from an attribute or Z."""
        self._topo_elevation_source = None
        self._topo_elevation_field_index = -1
        if layer is None or not layer.isValid():
            self._topo_elevation_status.setText(tr("Not detected."))
            self._topo_elevation_status.setStyleSheet("color: gray;")
            if hasattr(self, "_topo_extract_btn"):
                self._topo_extract_btn.setEnabled(False)
            return

        # Prefer well-known numeric elevation attributes when present.
        priority_tokens = (
            "elevation",
            "elev",
            "elv",
            "height",
            "hgt",
            "altitude",
            "contour",
            "z_value",
            "value",
            "표고",
            "고도",
            "등고",
        )
        numeric_fields = []
        for index, field in enumerate(layer.fields()):
            try:
                is_numeric = field.isNumeric()
            except Exception:
                is_numeric = field.typeName().lower() in (
                    "integer",
                    "integer64",
                    "real",
                    "double",
                    "numeric",
                )
            if is_numeric:
                numeric_fields.append((index, field.name()))
        numeric_fields = [
            item
            for item in numeric_fields
            if any(
                token == item[1].lower() or token in item[1].lower() for token in priority_tokens
            )
        ]

        for field_index, field_name in numeric_fields:
            values = []
            for feature in layer.getFeatures():
                value = feature[field_index]
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    continue
                if math.isfinite(number):
                    values.append(number)
                if len(values) >= 50:
                    break
            if values and (max(values) != min(values) or max(values) != 0):
                self._topo_elevation_source = "attribute"
                self._topo_elevation_field_index = field_index
                self._topo_elevation_status.setText(
                    tr("Detected elevation field: {field} ({minimum:g}–{maximum:g})").format(
                        field=field_name, minimum=min(values), maximum=max(values)
                    )
                )
                break

        # DXF contour polylines commonly carry elevation in geometry Z rather
        # than in an attribute column.
        if self._topo_elevation_source is None:
            z_values = []
            for feature in layer.getFeatures():
                for vertex in feature.geometry().vertices():
                    z = vertex.z()
                    if math.isfinite(z):
                        z_values.append(z)
                        break
                if len(z_values) >= 50:
                    break
            if z_values and (max(z_values) != min(z_values) or max(z_values) != 0):
                self._topo_elevation_source = "z"
                self._topo_elevation_status.setText(
                    tr("Detected geometry Z values ({minimum:g}–{maximum:g})").format(
                        minimum=min(z_values), maximum=max(z_values)
                    )
                )

        detected = self._topo_elevation_source is not None
        if detected:
            self._topo_elevation_status.setStyleSheet("color: #0F6E56; font-weight: bold;")
        else:
            self._topo_elevation_status.setText(
                tr("Elevation values were not detected in numeric fields or geometry Z.")
            )
            self._topo_elevation_status.setStyleSheet("color: #B23A2A;")
        if hasattr(self, "_topo_extract_btn"):
            self._topo_extract_btn.setEnabled(detected)

    def _extract_topographic_variables(self):
        """Create a mandatory DEM, then selected DEM-derived rasters."""
        contour_combo = self._topo_layer_combos.get("contours")
        layer = (
            contour_combo.currentLayer()
            if contour_combo is not None and hasattr(contour_combo, "currentLayer")
            else None
        )
        if layer is None or self._topo_elevation_source is None:
            QMessageBox.warning(
                self,
                tr("Topographic variables"),
                tr("Select contours with detectable elevation values first."),
            )
            return

        output_dir = self._topo_output_dir.text().strip()
        if not output_dir:
            QMessageBox.warning(self, tr("Topographic variables"), tr("Select an output folder."))
            return
        os.makedirs(output_dir, exist_ok=True)
        selected = [
            name for name, checkbox in self._topo_variable_checks.items() if checkbox.isChecked()
        ]
        paths = {"elevation": os.path.join(output_dir, "dem.tif")}
        paths.update({name: os.path.join(output_dir, f"{name}.tif") for name in selected})
        existing = [path for path in paths.values() if os.path.exists(path)]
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
                return

        progress = QProgressDialog(
            tr("Creating DEM from contours..."), tr("Cancel"), 0, 1 + len(selected), self
        )
        progress.setWindowTitle(tr("Topographic variables"))
        progress.setMinimumDuration(0)
        try:
            import processing

            value_source = 1 if self._topo_elevation_source == "z" else 0
            field_index = -1 if value_source == 1 else self._topo_elevation_field_index
            # Source type 1 = structure lines, preserving contour constraints.
            interpolation_data = f"{layer.id()}::~::{value_source}::~::{field_index}::~::1"
            method = self._topo_interpolation.currentData()
            algorithm = "qgis:tininterpolation" if method == "tin" else "qgis:idwinterpolation"
            parameters = {
                "INTERPOLATION_DATA": interpolation_data,
                "PIXEL_SIZE": self._topo_cell_size.value(),
                "EXTENT": layer.extent(),
                "OUTPUT": paths["elevation"],
            }
            if method == "tin":
                parameters["METHOD"] = 0
            else:
                parameters["DISTANCE_COEFFICIENT"] = 2.0
            processing.run(algorithm, parameters)
            progress.setValue(1)

            step = 1
            if "slope" in selected:
                processing.run(
                    "gdal:slope",
                    {
                        "INPUT": paths["elevation"],
                        "BAND": 1,
                        "SCALE": 1.0,
                        "AS_PERCENT": False,
                        "COMPUTE_EDGES": True,
                        "ZEVENBERGEN": False,
                        "OUTPUT": paths["slope"],
                    },
                )
                step += 1
                progress.setValue(step)
            if "aspect" in selected:
                processing.run(
                    "gdal:aspect",
                    {
                        "INPUT": paths["elevation"],
                        "BAND": 1,
                        "TRIG_ANGLE": False,
                        "ZERO_FLAT": True,
                        "COMPUTE_EDGES": True,
                        "ZEVENBERGEN": False,
                        "OUTPUT": paths["aspect"],
                    },
                )
                step += 1
                progress.setValue(step)
            if "twi" in selected:
                if not self._topo_twi_algorithm_id:
                    raise RuntimeError(
                        tr("TWI was selected, but no DEM-based SAGA TWI algorithm is available.")
                    )
                saga_algorithm = QgsApplication.processingRegistry().algorithmById(
                    self._topo_twi_algorithm_id
                )
                saga_params = {}
                for parameter in saga_algorithm.parameterDefinitions():
                    name = parameter.name()
                    upper = name.upper()
                    if upper in ("DEM", "ELEVATION"):
                        saga_params[name] = paths["elevation"]
                    elif upper in ("TWI", "WETNESS", "OUTPUT"):
                        saga_params[name] = paths["twi"]
                processing.run(self._topo_twi_algorithm_id, saga_params)
                step += 1
                progress.setValue(step)

            loaded = []
            for name, path in paths.items():
                if not os.path.isfile(path):
                    continue
                raster = QgsRasterLayer(path, name)
                if raster.isValid():
                    QgsProject.instance().addMapLayer(raster)
                    self._add_raster_item(raster.name(), raster.id(), False)
                    loaded.append(path)
            self._topo_status.setText(
                tr("Created {n} topographic raster(s).").format(n=len(loaded))
            )
            self._topo_status.setStyleSheet("color: #0F6E56; font-weight: bold;")
        except Exception as exc:
            self._topo_status.setText(
                tr("Topographic extraction failed: {error}").format(error=exc)
            )
            self._topo_status.setStyleSheet("color: #B23A2A;")
            QMessageBox.critical(self, tr("Topographic variables"), str(exc))
        finally:
            progress.close()

    def _detect_saga_twi_status(self) -> str:
        """Report whether a callable SAGA TWI algorithm is registered."""
        try:
            registry = QgsApplication.processingRegistry()
            candidates = (
                "sagang:topographicwetnessindexonestep",
                "saga:sagawetnessindex",
                "sagang:sagawetnessindex",
            )
            for algorithm_id in candidates:
                if registry.algorithmById(algorithm_id) is not None:
                    self._topo_twi_algorithm_id = algorithm_id
                    return tr("SAGA TWI available: {algorithm}").format(algorithm=algorithm_id)
        except Exception:
            pass
        self._topo_twi_algorithm_id = None
        return tr(
            "SAGA TWI provider was not detected. Install or enable the SAGA "
            "Processing provider before extracting TWI."
        )

    def _browse_topo_output_dir(self):
        start = self._topo_output_dir.text().strip() or self._directory
        path = QFileDialog.getExistingDirectory(self, tr("Select topographic output folder"), start)
        if path:
            self._topo_output_dir.setText(path)
