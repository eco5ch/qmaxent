"""Persist GBIF records and query provenance as a single GeoPackage."""

import json
import os
import uuid

from qgis.core import (
    QgsFeature,
    QgsField,
    QgsGeometry,
    QgsPointXY,
    QgsProject,
    QgsVectorFileWriter,
    QgsVectorLayer,
)
from qgis.PyQt.QtCore import QVariant

FIELDS = [
    ("gbifID", QVariant.String),
    ("scientificName", QVariant.String),
    ("species", QVariant.String),
    ("taxonKey", QVariant.LongLong),
    ("decimalLongitude", QVariant.Double),
    ("decimalLatitude", QVariant.Double),
    ("eventDate", QVariant.String),
    ("year", QVariant.Int),
    ("basisOfRecord", QVariant.String),
    ("occurrenceStatus", QVariant.String),
    ("coordinateUncertaintyInMeters", QVariant.Double),
    ("countryCode", QVariant.String),
    ("datasetKey", QVariant.String),
    ("institutionCode", QVariant.String),
    ("occurrenceID", QVariant.String),
    ("recordedBy", QVariant.String),
    ("license", QVariant.String),
    ("references", QVariant.String),
    ("issues", QVariant.String),
    ("gbifURL", QVariant.String),
]


def save_gbif(payload, destination, taxon):
    """Called on QGIS's main thread. Replace the destination only on success."""
    destination = os.path.abspath(destination)
    if not destination.lower().endswith(".gpkg"):
        raise ValueError("Output file must have a .gpkg extension.")
    if not payload["records"]:
        raise ValueError("No occurrence records to save.")
    for existing in QgsProject.instance().mapLayers().values():
        if os.path.normcase(existing.source().split("|")[0]) == os.path.normcase(destination):
            raise ValueError(
                "The output is open in QGIS. Remove that layer or choose another file."
            )
    layer = QgsVectorLayer("Point?crs=EPSG:4326", "gbif_occurrences", "memory")
    provider = layer.dataProvider()
    provider.addAttributes([QgsField(name, kind) for name, kind in FIELDS])
    layer.updateFields()
    features = []
    for row in payload["records"]:
        feature = QgsFeature(layer.fields())
        feature.setGeometry(
            QgsGeometry.fromPointXY(
                QgsPointXY(float(row["decimalLongitude"]), float(row["decimalLatitude"]))
            )
        )
        values = dict(row)
        values["gbifID"] = str(row.get("key") or row.get("gbifID") or "")
        values["gbifURL"] = "https://www.gbif.org/occurrence/" + values["gbifID"]
        values["issues"] = json.dumps(row.get("issues", []), ensure_ascii=False)
        attributes = []
        for name, kind in FIELDS:
            value = values.get(name)
            if value is not None:
                try:
                    value = (
                        float(value)
                        if kind == QVariant.Double
                        else int(value)
                        if kind in (QVariant.Int, QVariant.LongLong)
                        else str(value)
                    )
                except (ValueError, TypeError):
                    value = None
            attributes.append(value)
        feature.setAttributes(attributes)
        features.append(feature)
    ok, _ = provider.addFeatures(features)
    if not ok:
        raise RuntimeError("Could not build GBIF point features.")
    layer.updateExtents()
    metadata = QgsVectorLayer("None", "gbif_query", "memory")
    metadata.dataProvider().addAttributes(
        [QgsField("key", QVariant.String), QgsField("value", QVariant.String)]
    )
    metadata.updateFields()
    provenance = {
        "source": "GBIF occurrence search API https://api.gbif.org/v1/occurrence/search",
        "taxon": taxon,
        "parameters": payload["parameters"],
        "retrieved_at": payload["retrieved_at"],
        "total_matching": payload["total"],
        "saved_records": len(features),
        "truncated": payload["truncated"],
        "note": "Retain datasetKey and license for source attribution. This API search has no download DOI.",
    }
    for key, value in provenance.items():
        feature = QgsFeature(metadata.fields())
        feature.setAttributes([key, json.dumps(value, ensure_ascii=False)])
        metadata.dataProvider().addFeatures([feature])
    os.makedirs(os.path.dirname(destination), exist_ok=True)
    temporary = os.path.join(os.path.dirname(destination), f".gbif_{uuid.uuid4().hex}.gpkg")
    try:
        for source, name in ((layer, "occurrences"), (metadata, "gbif_query")):
            options = QgsVectorFileWriter.SaveVectorOptions()
            options.driverName = "GPKG"
            options.fileEncoding = "UTF-8"
            options.layerName = name
            if name == "gbif_query":
                options.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteLayer
            error, message, *_ = QgsVectorFileWriter.writeAsVectorFormatV3(
                source, temporary, QgsProject.instance().transformContext(), options
            )
            if error != QgsVectorFileWriter.NoError:
                raise RuntimeError(message)
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
    return destination + "|layername=occurrences"
