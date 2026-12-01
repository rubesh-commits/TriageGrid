"""Tests for app/core/export.py."""

import csv
import io
import json

from app.core.export import CSV_COLUMNS, detections_to_csv, detections_to_geojson
from app.core.loaders import load_all_data


def test_export_geojson_and_csv():
    data = load_all_data()
    n = len(data.detections.features)

    gj = json.loads(detections_to_geojson(data.detections))
    assert gj["type"] == "FeatureCollection"
    assert len(gj["features"]) == n

    csv_text = detections_to_csv(data.detections)
    rows = list(csv.reader(io.StringIO(csv_text)))
    assert rows[0] == CSV_COLUMNS
    assert len(rows) == n + 1
