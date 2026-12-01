"""FastAPI route handlers (thin layer delegating to app/core and app/agents)."""

from __future__ import annotations

import asyncio
import hashlib
import json

import numpy as np
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image

from app.agents.orchestrator import run_analysis
from app.config import settings
from app.core.detector import (
    ANNOTATED_VIDEO_PATH,
    FRAMES_DIR,
    WEB_FRAMES_DIR,
    Detector,
)
from app.core.evaluation import evaluate_all_modes, evaluate_georeferencing
from app.core.export import detections_to_csv, detections_to_geojson
from app.core.georeference import georeference_batch, pixel_to_ground
from app.core.gnss import PositionFix, parse_nmea_sentence
from app.core.google_geo import GoogleGeoClient
from app.core.loaders import AppData
from app.core.routing import shortest_route
from app.core.satellite import AFTER_PATH, BEFORE_PATH, load_satellite_analysis
from app.schemas import (
    AnalysisRunRequest,
    GeoreferenceRequest,
    GeoreferenceResponse,
    GnssParseRequest,
    RouteRequest,
    RouteResponse,
)

router = APIRouter()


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
    flights: list[dict] = []
    for frame in data.flight_metadata:
        payload = frame.model_dump()
        payload["image_available"] = (
            WEB_FRAMES_DIR / f"{frame.frame_id}.webp"
        ).is_file() or (FRAMES_DIR / f"{frame.frame_id}.jpg").is_file()
        flights.append(payload)
    return {
        "scenario": data.scenario.model_dump(),
        "flight_metadata": flights,
        "detections": data.detections.model_dump(),
    }


@router.get("/api/frames/{frame_id}")
def get_frame_image(frame_id: str, request: Request) -> FileResponse:
    """Serve the bundled UAV frame image for an allowlisted frame ID."""
    data = _get_data(request)
    if frame_id not in data.frames_by_id:
        raise HTTPException(status_code=404, detail="Unknown frame_id.")

    for candidate, mtype in (
        (WEB_FRAMES_DIR / f"{frame_id}.webp", "image/webp"),
        (FRAMES_DIR / f"{frame_id}.jpg", "image/jpeg"),
    ):
        if candidate.is_file():
            return FileResponse(
                str(candidate),
                media_type=mtype,
                headers={"Cache-Control": "public, max-age=3600"},
            )
    raise HTTPException(status_code=404, detail="Frame image not bundled.")


@router.get("/api/media/annotated_video")
def get_annotated_video() -> FileResponse:
    """Serve the rendered annotated UAV video."""
    if not ANNOTATED_VIDEO_PATH.is_file():
        raise HTTPException(status_code=404, detail="Annotated video not bundled.")
    return FileResponse(
        str(ANNOTATED_VIDEO_PATH),
        media_type="video/mp4",
        filename="annotated_uav.mp4",
        headers={"Cache-Control": "public, max-age=3600"},
    )


def _get_satellite_analysis():
    try:
        return load_satellite_analysis()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/satellite")
def get_satellite() -> dict:
    """Return multi-temporal satellite change statistics and per-zone exposure."""
    analysis = _get_satellite_analysis()
    return {
        **analysis.stats,
        "zones": analysis.zones,
        "before_url": "/api/satellite/before",
        "after_url": "/api/satellite/after",
        "change_overlay_url": "/api/satellite/change.png",
        "change_geojson_url": "/api/satellite/change.geojson",
    }


@router.get("/api/satellite/before")
def get_satellite_before() -> FileResponse:
    """Serve the pre-event satellite tile."""
    if not BEFORE_PATH.is_file():
        raise HTTPException(
            status_code=404, detail="Satellite before tile not bundled."
        )
    return FileResponse(
        str(BEFORE_PATH),
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/api/satellite/after")
def get_satellite_after() -> FileResponse:
    """Serve the post-event satellite tile."""
    if not AFTER_PATH.is_file():
        raise HTTPException(status_code=404, detail="Satellite after tile not bundled.")
    return FileResponse(
        str(AFTER_PATH),
        media_type="image/jpeg",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/api/satellite/change.png")
def get_satellite_change_overlay() -> Response:
    """Serve the transparent change overlay aligned with the satellite tiles."""
    analysis = _get_satellite_analysis()
    return Response(
        content=analysis.overlay_png,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@router.get("/api/satellite/change.geojson")
def get_satellite_change_geojson() -> JSONResponse:
    """Download the image-derived change blocks as GeoJSON."""
    analysis = _get_satellite_analysis()
    return JSONResponse(
        content=analysis.change_geojson,
        media_type="application/geo+json",
        headers={
            "Content-Disposition": 'attachment; filename="satellite_change.geojson"'
        },
    )


@router.get("/api/roads")
def get_roads(request: Request) -> dict:
    """Return road network as GeoJSON."""
    return _get_data(request).roads_geojson


@router.get("/api/facilities")
def get_facilities(request: Request) -> list[dict]:
    """Return hospitals, shelters, and schools."""
    return [f.model_dump() for f in _get_data(request).facilities]


@router.get("/api/google/facilities")
async def get_google_facilities(request: Request) -> dict:
    """Opt-in Google Places API (New) lookup; returns disabled/fallback when no key is set."""
    data = _get_data(request)
    if not settings.google_maps_api_key.strip():
        return {
            "status": "disabled",
            "fallback": True,
            "source_label": "fallback: illustrative data",
            "facilities": [f.model_dump() for f in data.facilities],
        }
    min_lon, min_lat, max_lon, max_lat = data.scenario.bbox
    c_lat = (min_lat + max_lat) / 2.0
    c_lon = (min_lon + max_lon) / 2.0
    client = GoogleGeoClient(api_key=settings.google_maps_api_key)
    res = await asyncio.to_thread(
        client.fetch_nearby_facilities, c_lat, c_lon, 2000.0, data.facilities
    )
    res["status"] = "fallback" if res["fallback"] else "ok"
    return res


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


@router.get("/api/georeference/evaluation")
def get_georef_evaluation(request: Request) -> dict:
    """Evaluate georeferencing accuracy against the 10 m target, overall and per GNSS mode."""
    data = _get_data(request)
    base = evaluate_georeferencing(data.ground_truth, data.frames_by_id).model_dump()
    base["by_mode"] = evaluate_all_modes(data.ground_truth, data.frames_by_id)
    return base


@router.post("/api/gnss/parse", response_model=PositionFix)
def post_gnss_parse(payload: GnssParseRequest) -> PositionFix:
    """Parse and validate an NMEA GGA or RMC sentence (NavIC GI, GPS GP, Multi GN)."""
    try:
        return parse_nmea_sentence(payload.sentence)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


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
async def post_analysis_run(
    request: Request, payload: AnalysisRunRequest | None = None
) -> dict:
    """Run the five-agent pipeline (cached by scenario + weights, non-blocking)."""
    data = _get_data(request)
    weights = (
        payload.weights.model_dump()
        if (payload and payload.weights)
        else settings.scoring_weights
    )
    cache: dict[str, dict] = request.app.state.analysis_cache
    cache_key = hashlib.sha256(
        json.dumps(
            {"scenario": data.scenario.name, "weights": weights}, sort_keys=True
        ).encode("utf-8")
    ).hexdigest()

    if cache_key not in cache:
        cache[cache_key] = await asyncio.to_thread(
            run_analysis, data, weights, request.app.state.detector
        )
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


@router.get("/api/detect")
async def detect_frame_query(frame_id: str, request: Request) -> dict:
    """Query-parameter alias for /api/detect/{frame_id}."""
    return await detect_frame(frame_id, request)


@router.get("/api/detect/{frame_id}")
async def detect_frame(frame_id: str, request: Request) -> dict:
    """Run ONNX object detection + classical CV flood extraction on an allowlisted UAV frame."""
    data = _get_data(request)
    if frame_id not in data.frames_by_id:
        raise HTTPException(status_code=404, detail="Unknown frame_id.")

    img_path = FRAMES_DIR / f"{frame_id}.jpg"
    if not img_path.is_file():
        raise HTTPException(status_code=404, detail="Frame image not bundled.")

    detector: Detector = request.app.state.detector

    def _run_detect() -> dict:
        with Image.open(img_path) as img:
            return detector.detect_image(img.convert("RGB"))

    result = await asyncio.to_thread(_run_detect)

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
