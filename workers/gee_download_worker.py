"""Direct Google Earth Engine GeoTIFF download worker."""

import os
import traceback
import urllib.request

from qgis.PyQt.QtCore import QThread, pyqtSignal

from ..i18n import tr

OPTICAL_SOURCES = {
    "Sentinel-2": "COPERNICUS/S2_SR_HARMONIZED",
    "Landsat-8": "LANDSAT/LC08/C02/T1_L2",
    "Landsat-9": "LANDSAT/LC09/C02/T1_L2",
}
INDICES = {"ndvi", "ndwi", "nbr", "evi"}


def output_filename(name, sensor):
    if name in INDICES:
        return f"{name}_{sensor.lower().replace('-', '')}.tif"
    return f"{name}.tif"


class GeeDownloadWorker(QThread):
    """Build selected EE products and download one GeoTIFF per variable."""

    progress = pyqtSignal(int, str)
    result = pyqtSignal(bool, list, str)

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self._config = config
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    @staticmethod
    def _optical_indices(ee, region, start, end, cloud, composite, sensor):
        landsat = sensor != "Sentinel-2"

        def mask_clouds(image):
            if landsat:
                # Exclude fill, dilated cloud, cirrus, cloud, shadow and snow.
                clear = image.select("QA_PIXEL").bitwiseAnd(63).eq(0)
                clear = clear.And(image.select("QA_RADSAT").eq(0))
                return (
                    image.select(
                        ["SR_B2", "SR_B3", "SR_B4", "SR_B5", "SR_B7"],
                        ["B2", "B3", "B4", "B8", "B12"],
                    )
                    .updateMask(clear)
                    .multiply(0.0000275)
                    .subtract(0.2)
                )
            scl = image.select("SCL")
            mask = scl.neq(3).And(scl.neq(8)).And(scl.neq(9)).And(scl.neq(10)).And(scl.neq(11))
            return image.updateMask(mask).divide(10000).copyProperties(image, ["system:time_start"])

        def add_indices(image):
            def difference(a, b):
                if not landsat:
                    return image.normalizedDifference([a, b])
                # normalizedDifference masks negative corrected reflectance.
                x, y = image.select(a), image.select(b)
                total = x.add(y)
                return x.subtract(y).divide(total).updateMask(total.neq(0))

            ndvi = difference("B8", "B4").rename("ndvi")
            ndwi = difference("B3", "B8").rename("ndwi")
            nbr = difference("B8", "B12").rename("nbr")
            evi = image.expression(
                "2.5 * ((nir - red) / (nir + 6 * red - 7.5 * blue + 1))",
                {"nir": image.select("B8"), "red": image.select("B4"), "blue": image.select("B2")},
            ).rename("evi")
            return ndvi.addBands(evi).addBands(ndwi).addBands(nbr)

        base_collection = (
            ee.ImageCollection(OPTICAL_SOURCES[sensor]).filterBounds(region).filterDate(start, end)
        )
        base_count = int(base_collection.size().getInfo())
        if base_count == 0:
            raise RuntimeError(
                tr(
                    "No {sensor} images intersect the selected area from {start} to {end} (exclusive)."
                ).format(sensor=sensor, start=start, end=end)
            )
        field = "CLOUD_COVER" if landsat else "CLOUDY_PIXEL_PERCENTAGE"
        cloud_collection = base_collection.filter(ee.Filter.lte(field, cloud))
        cloud_count = int(cloud_collection.size().getInfo())
        relaxed = cloud_count == 0
        source_collection = base_collection if relaxed else cloud_collection
        collection = source_collection.map(mask_clouds).map(add_indices)
        if composite == "mean":
            image = collection.mean()
        elif composite == "max":
            image = collection.max()
        elif composite == "min":
            image = collection.min()
        else:
            image = collection.median()
        return image, base_count, cloud_count, relaxed

    def run(self):
        paths = []
        part_path = None
        try:
            import ee

            cfg = self._config
            ee.Initialize(project=cfg["project_id"])
            region = ee.Geometry(cfg["region_geojson"])
            variables = cfg["variables"]
            os.makedirs(cfg["output_dir"], exist_ok=True)

            elevation = ee.Image("USGS/SRTMGL1_003").select("elevation")
            terrain = ee.Terrain.products(elevation)
            products = {
                "elevation": elevation.rename("elevation"),
                "slope": terrain.select("slope").rename("slope"),
                "aspect": terrain.select("aspect").rename("aspect"),
                "landcover": (
                    ee.ImageCollection("ESA/WorldCover/v200")
                    .first()
                    .select("Map")
                    .rename("landcover")
                ),
            }
            if "dynamic_world" in variables:
                scenes = (
                    ee.ImageCollection("GOOGLE/DYNAMICWORLD/V1")
                    .filterBounds(region)
                    .filterDate(cfg["start_date"], cfg["end_date"])
                    .select("label")
                )
                if not scenes.limit(1).size().getInfo():
                    raise RuntimeError(tr("No Dynamic World scenes for this area and period."))
                products["dynamic_world"] = scenes.mode().rename("dynamic_world").toUint8()
            if "dsm_alos" in variables:
                alos = ee.ImageCollection("JAXA/ALOS/AW3D30/V4_1").filterBounds(region)
                if int(alos.size().getInfo()) == 0:
                    raise RuntimeError("No ALOS DSM tiles intersect the selected region.")
                products["dsm_alos"] = (
                    alos.map(lambda tile: tile.select("DSM").updateMask(tile.select("MSK").neq(1)))
                    .mosaic()
                    .rename("dsm_alos")
                )
            worldclim = ee.Image("WORLDCLIM/V1/BIO")
            temperature_scales = {
                "bio01": 0.1,
                "bio02": 0.1,
                "bio04": 0.01,
                "bio05": 0.1,
                "bio06": 0.1,
                "bio07": 0.1,
                "bio08": 0.1,
                "bio09": 0.1,
                "bio10": 0.1,
                "bio11": 0.1,
            }
            for name in variables:
                if name.startswith("bio"):
                    image = worldclim.select(name)
                    if name in temperature_scales:
                        image = image.multiply(temperature_scales[name])
                    products[name] = image.rename(name)
            sensor = cfg.get("sensor", "Sentinel-2")
            optical = INDICES.intersection(variables)
            if optical:
                indices, base_count, cloud_count, relaxed = self._optical_indices(
                    ee,
                    region,
                    cfg["start_date"],
                    cfg["end_date"],
                    cfg["cloud"],
                    cfg["composite"],
                    sensor,
                )
                if relaxed:
                    self.progress.emit(
                        0,
                        tr(
                            "No scenes met the cloud-cover limit; using all {n} scenes with pixel-level cloud masking."
                        ).format(n=base_count),
                    )
                for name in optical:
                    products[name] = indices.select(name)

            total = len(variables)
            for index, name in enumerate(variables, start=1):
                if self._cancelled:
                    self.result.emit(False, paths, "Download cancelled.")
                    return
                label = f"{sensor} {name.upper()}" if name in optical else name
                self.progress.emit(
                    int((index - 1) / total * 100), tr("Preparing {name}...").format(name=label)
                )
                image = products[name].clip(region)
                if name == "dynamic_world":
                    # Class zero means water; never fill missing observations with zero.
                    image = image.unmask(255, False)
                url = image.getDownloadURL(
                    {
                        "name": name,
                        "region": region,
                        # WorldClim BIO outputs are standardized to a 1 km grid,
                        # independent of the general GEE resolution control.
                        "scale": (1000 if name.startswith("bio") else cfg["scale"]),
                        "crs": cfg["crs"],
                        "format": "GEO_TIFF",
                    }
                )
                if self._cancelled:
                    self.result.emit(False, paths, "Download cancelled.")
                    return
                out_path = os.path.join(cfg["output_dir"], output_filename(name, sensor))
                part_path = out_path + ".part"
                self.progress.emit(
                    int((index - 0.5) / total * 100), tr("Downloading {name}...").format(name=label)
                )
                with (
                    urllib.request.urlopen(url, timeout=300) as response,
                    open(part_path, "wb") as output,
                ):
                    while True:
                        if self._cancelled:
                            self.result.emit(False, paths, "Download cancelled.")
                            return
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        output.write(chunk)
                if self._cancelled:
                    self.result.emit(False, paths, "Download cancelled.")
                    return
                if name == "dynamic_world":
                    from osgeo import gdal

                    dataset = gdal.Open(part_path, gdal.GA_Update)
                    if dataset is None:
                        raise RuntimeError("Invalid Dynamic World GeoTIFF")
                    try:
                        if dataset.GetRasterBand(1).SetNoDataValue(255) != gdal.CE_None:
                            raise RuntimeError("Cannot set Dynamic World NoData")
                    finally:
                        dataset = None
                # GDAL's PAM statistics must not survive replacement of a TIFF.
                aux_path = out_path + ".aux.xml"
                if os.path.isfile(aux_path):
                    os.remove(aux_path)
                os.replace(part_path, out_path)
                paths.append(out_path)
                part_path = None

            self.progress.emit(100, "Download complete.")
            self.result.emit(True, paths, "Download complete.")
        except Exception as exc:
            if self._cancelled:
                self.result.emit(False, paths, "Download cancelled.")
            else:
                self.result.emit(False, paths, f"{exc}\n{traceback.format_exc()}")
        finally:
            if part_path and os.path.isfile(part_path):
                try:
                    os.remove(part_path)
                except OSError:
                    pass
