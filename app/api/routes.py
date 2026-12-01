"""FastAPI route handlers (thin layer delegating to app/core and app/agents)."""

from __future__ import annotations

import hashlib
import json

import numpy as np
from fastapi import APIRouter, HTTPException, Request, Response
from PIL import Image

from app.agents.orchestrator import run_analysis
from app.agents.prompts import AGENT_PROMPTS
from app.config import settings
from app.core.detector import FRAMES_DIR, Detector
from app.core.evaluation import evaluate_georeferencing
from app.core.export import detections_to_csv, detections_to_geojson
from app.core.georeference import georeference_batch, pixel_to_ground
from app.core.loaders import AppData
from app.core.routing import shortest_route
from app.schemas import (
    AnalysisRunRequest,
    GeoreferenceRequest,
    GeoreferenceResponse,
    GeorefEvaluationResponse,
    RouteRequest,
    RouteResponse,
)

router = APIRouter()

COVERAGE_TABLE = [
    {
        "id": "R1",
        "requirement": "Collect and combine multisource, multimodal, multi-temporal data",
        "implementation": "Satellite before/after tiles, UAV frames with metadata, road graph, facilities, population, resources",
        "screen": "Data & Exports",
        "source": "app/data/, app/core/loaders.py",
        "tests": "tests/test_loaders.py",
    },
    {
        "id": "R2",
        "requirement": "Detect objects and grade damage",
        "implementation": "Detections for person, vehicle, building, flooded_area, road_damage; damage grades none/minor/major/destroyed",
        "screen": "UAV Viewer, Overview",
        "source": "app/data/detections.geojson, app/agents/damage_analyst.py",
        "tests": "tests/test_agents.py",
    },
    {
        "id": "R3",
        "requirement": "Find real-world locations (georeferencing)",
        "implementation": "Pixel -> ground projection from UAV GNSS, altitude, heading, gimbal pitch, intrinsics",
        "screen": "Georeferencing Lab",
        "source": "app/core/georeference.py",
        "tests": "tests/test_georeference.py",
    },
    {
        "id": "R4",
        "requirement": "Analyse locations and access",
        "implementation": "Road graph with flooded/blocked edges, nearest facilities, reachable routes",
        "screen": "Overview, Response Plan",
        "source": "app/core/routing.py, app/agents/spatial_reasoner.py",
        "tests": "tests/test_routing.py",
    },
    {
        "id": "R5",
        "requirement": "Coordinate specialised AI agents",
        "implementation": "Five agents plus orchestrator with full step-by-step trace",
        "screen": "Agents",
        "source": "app/agents/",
        "tests": "tests/test_agents.py",
    },
    {
        "id": "R6",
        "requirement": "Recommend response actions and prioritise",
        "implementation": "Priority score per zone with factor contributions; allocation of teams/equipment/supplies",
        "screen": "Response Plan",
        "source": "app/core/scoring.py, app/core/allocation.py",
        "tests": "tests/test_scoring.py, tests/test_allocation.py",
    },
    {
        "id": "R7",
        "requirement": "Show results clearly and export",
        "implementation": "Annotated frame player, map, GeoJSON and CSV export",
        "screen": "UAV Viewer, Overview, Data & Exports",
        "source": "web/src/, app/core/export.py",
        "tests": "tests/test_api.py, tests/test_export.py",
    },
    {
        "id": "D8",
        "requirement": "Evaluate georeferencing accuracy vs 10 m target",
        "implementation": "Seeded error simulation, mean/median/RMSE/P90/max, % under 10 m",
        "screen": "Georeferencing Lab",
        "source": "app/core/evaluation.py",
        "tests": "tests/test_evaluation.py",
    },
]


def _get_data(request: Request) -> AppData:
    return request.app.state.data


@router.get("/healthz")
def healthz() -> dict[str, str]:
    """Liveness check."""
    return {"status": "ok"}


@router.get("/api/scenario")
def get_scenario(request: Request) -> dict:
    """Return scenario metadata, zones, data sources, and flight metadata."""
    data = _get_data(request)
    return {
        "scenario": data.scenario.model_dump(),
        "flight_metadata": [f.model_dump() for f in data.flight_metadata],
        "detections": data.detections.model_dump(),
    }


@router.get("/api/roads")
def get_roads(request: Request) -> dict:
    """Return road network as GeoJSON."""
    return _get_data(request).roads_geojson


@router.get("/api/facilities")
def get_facilities(request: Request) -> list[dict]:
    """Return hospitals, shelters, and schools."""
    return [f.model_dump() for f in _get_data(request).facilities]


@router.get("/api/resources")
def get_resources(request: Request) -> list[dict]:
    """Return response bases and available units."""
    return [r.model_dump() for r in _get_data(request).resources]


@router.post("/api/georeference", response_model=GeoreferenceResponse)
def post_georeference(payload: GeoreferenceRequest) -> GeoreferenceResponse:
    """Compute ground coordinates from pixel + UAV pose + camera intrinsics."""
    try:
        lat, lon, steps = pixel_to_ground(
            payload.pixel.u,
            payload.pixel.v,
            payload.uav,
            payload.camera,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return GeoreferenceResponse(lat=round(lat, 7), lon=round(lon, 7), steps=steps)


@router.get("/api/georeference/evaluation", response_model=GeorefEvaluationResponse)
def get_georef_evaluation(request: Request) -> GeorefEvaluationResponse:
    """Evaluate georeferencing accuracy against the 10 m target."""
    data = _get_data(request)
    return evaluate_georeferencing(data.ground_truth, data.frames_by_id)


@router.post("/api/route", response_model=RouteResponse)
def post_route(payload: RouteRequest, request: Request) -> RouteResponse:
    """Compute shortest passable route for a vehicle type."""
    data = _get_data(request)
    return shortest_route(
        data.road_graph,
        payload.origin.lat,
        payload.origin.lon,
        payload.destination.lat,
        payload.destination.lon,
        vehicle_type=payload.vehicle_type,
    )


@router.post("/api/analysis/run")
def post_analysis_run(request: Request, payload: AnalysisRunRequest | None = None) -> dict:
    """Run the five-agent pipeline (cached by scenario + weights)."""
    data = _get_data(request)
    weights = payload.weights.model_dump() if (payload and payload.weights) else settings.scoring_weights
    cache: dict[str, dict] = request.app.state.analysis_cache
    cache_key = hashlib.sha256(
        json.dumps({"scenario": data.scenario.name, "weights": weights}, sort_keys=True).encode("utf-8")
    ).hexdigest()

    if cache_key not in cache:
        cache[cache_key] = run_analysis(data, weights=weights)
    return cache[cache_key]


@router.get("/api/export/detections.geojson")
def export_geojson(request: Request) -> Response:
    """Download georeferenced detections as GeoJSON."""
    content = detections_to_geojson(_get_data(request).detections)
    return Response(
        content=content,
        media_type="application/geo+json",
        headers={"Content-Disposition": 'attachment; filename="detections.geojson"'},
    )


@router.get("/api/export/detections.csv")
def export_csv(request: Request) -> Response:
    """Download georeferenced detections as CSV."""
    content = detections_to_csv(_get_data(request).detections)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="detections.csv"'},
    )


@router.get("/api/coverage")
def get_coverage() -> list[dict]:
    """Return requirements traceability table."""
    return COVERAGE_TABLE


@router.get("/api/prompts")
def get_prompts() -> list[dict]:
    """Return structured agent prompts."""
    return AGENT_PROMPTS


@router.get("/api/detect/{frame_id}")
def detect_frame(frame_id: str, request: Request) -> dict:
    """Run ONNX object detection + classical CV flood extraction on an allowlisted UAV frame."""
    data = _get_data(request)
    if frame_id not in data.frames_by_id:
        raise HTTPException(status_code=404, detail="Unknown frame_id.")

    img_path = FRAMES_DIR / f"{frame_id}.jpg"
    if not img_path.is_file():
        raise HTTPException(status_code=404, detail="Frame image not bundled.")

    detector: Detector = request.app.state.detector
    with Image.open(img_path) as img:
        rgb = img.convert("RGB")
        result = detector.detect_image(rgb)

    frame = data.frames_by_id[frame_id]
    dets = result["detections"]
    if dets:
        u_arr = np.array([d["bbox"][0] + d["bbox"][2] / 2.0 for d in dets], dtype=float)
        v_arr = np.array([d["bbox"][1] + d["bbox"][3] / 2.0 for d in dets], dtype=float)
        n = len(dets)
        lats, lons = georeference_batch(
            u_arr,
            v_arr,
            np.full(n, frame.uav.lat),
            np.full(n, frame.uav.lon),
            np.full(n, frame.uav.height_m),
            np.full(n, frame.uav.heading_deg),
            np.full(n, frame.uav.pitch_deg),
            frame.camera.fx,
            frame.camera.fy,
            frame.camera.cx,
            frame.camera.cy,
        )
        for d, lat, lon in zip(dets, lats, lons):
            d["lat"] = round(float(lat), 7)
            d["lon"] = round(float(lon), 7)

    result["frame_id"] = frame_id
    result["pose_status"] = "simulated"
    return result
