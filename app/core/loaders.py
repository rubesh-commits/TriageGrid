"""Load and validate scenario fixtures once at startup."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import networkx as nx

from app.config import settings
from app.core.routing import build_road_graph
from app.schemas import (
    DetectionCollection,
    Facility,
    FlightFrameMeta,
    GroundTruthPoint,
    ResourceBase,
    ScenarioData,
)


@dataclass
class AppData:
    """Validated in-memory scenario data."""

    scenario: ScenarioData
    detections: DetectionCollection
    flight_metadata: list[FlightFrameMeta]
    frames_by_id: dict[str, FlightFrameMeta]
    roads_geojson: dict
    road_graph: nx.Graph
    facilities: list[Facility]
    resources: list[ResourceBase]
    ground_truth: list[GroundTruthPoint]


def _read_json(path: Path) -> dict | list:
    if not path.exists():
        raise FileNotFoundError(f"Required data file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_all_data(data_dir: Path | None = None) -> AppData:
    """Load and validate all scenario files; fail fast on invalid data."""
    d = data_dir or settings.data_dir

    scenario = ScenarioData.model_validate(_read_json(d / "scenario.json"))
    detections = DetectionCollection.model_validate(
        _read_json(d / "detections.geojson")
    )

    raw_frames = _read_json(d / "flight_metadata.json")
    flight_metadata = [FlightFrameMeta.model_validate(item) for item in raw_frames]
    frames_by_id = {f.frame_id: f for f in flight_metadata}

    roads_geojson = _read_json(d / "roads.geojson")
    if (
        not isinstance(roads_geojson, dict)
        or roads_geojson.get("type") != "FeatureCollection"
    ):
        raise ValueError("roads.geojson must be a GeoJSON FeatureCollection")
    road_graph = build_road_graph(roads_geojson)

    raw_facilities = _read_json(d / "facilities.json")
    facilities = [Facility.model_validate(item) for item in raw_facilities]

    raw_resources = _read_json(d / "resources.json")
    resources = [ResourceBase.model_validate(item) for item in raw_resources]

    raw_gt = _read_json(d / "georef_ground_truth.json")
    ground_truth = [GroundTruthPoint.model_validate(item) for item in raw_gt]

    return AppData(
        scenario=scenario,
        detections=detections,
        flight_metadata=flight_metadata,
        frames_by_id=frames_by_id,
        roads_geojson=roads_geojson,
        road_graph=road_graph,
        facilities=facilities,
        resources=resources,
        ground_truth=ground_truth,
    )
