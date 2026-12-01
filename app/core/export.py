"""GeoJSON and CSV serialisation for georeferenced detection records."""

from __future__ import annotations

import csv
import io
import json

from app.schemas import DetectionCollection

CSV_COLUMNS = [
    "id",
    "object_class",
    "damage_level",
    "confidence",
    "bbox_x",
    "bbox_y",
    "bbox_w",
    "bbox_h",
    "latitude",
    "longitude",
    "frame_id",
    "timestamp",
    "source",
    "zone_id",
]


def detections_to_geojson(detections: DetectionCollection) -> str:
    """Serialise DetectionCollection to GeoJSON string."""
    return json.dumps(detections.model_dump(), indent=2)


def detections_to_csv(detections: DetectionCollection) -> str:
    """Serialise DetectionCollection to CSV string with standard columns."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(CSV_COLUMNS)
    for feat in detections.features:
        props = feat.properties
        coords = feat.geometry.get("coordinates", [0.0, 0.0])
        lon, lat = coords[0], coords[1]
        bx, by, bw, bh = props.bbox
        writer.writerow(
            [
                props.id,
                props.object_class,
                props.damage_level,
                props.confidence,
                bx,
                by,
                bw,
                bh,
                lat,
                lon,
                props.frame_id,
                props.timestamp,
                props.source,
                props.zone_id,
            ]
        )
    return buf.getvalue()
