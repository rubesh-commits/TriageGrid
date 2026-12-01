"""Pydantic models for data validation, API requests, and responses."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

ObjectClass = Literal["person", "vehicle", "building", "flooded_area", "road_damage"]
DamageLevel = Literal["none", "minor", "major", "destroyed", "not_applicable"]
RoadStatus = Literal["open", "flooded", "damaged", "blocked"]
VehicleType = Literal["truck", "ambulance", "rescue_boat"]
FacilityType = Literal["hospital", "shelter", "school"]


class UAVPose(BaseModel):
    """UAV position and orientation."""

    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    height_m: float = Field(..., gt=0.0, le=5000.0)
    heading_deg: float = Field(..., ge=-360.0, le=360.0)
    pitch_deg: float = Field(..., gt=0.0, le=90.0)


class CameraIntrinsics(BaseModel):
    """Pinhole camera intrinsics in pixels."""

    fx: float = Field(..., gt=0.0, le=50000.0)
    fy: float = Field(..., gt=0.0, le=50000.0)
    cx: float = Field(..., ge=0.0, le=20000.0)
    cy: float = Field(..., ge=0.0, le=20000.0)


class PixelCoord(BaseModel):
    """Image pixel coordinate."""

    u: float = Field(..., ge=0.0, le=20000.0)
    v: float = Field(..., ge=0.0, le=20000.0)


class GeoreferenceRequest(BaseModel):
    """Request body for POST /api/georeference."""

    uav: UAVPose
    camera: CameraIntrinsics
    pixel: PixelCoord


class GeoreferenceSteps(BaseModel):
    """Intermediate calculation steps for explainability."""

    a: float
    b: float
    ray_ned: list[float]
    scale_t: float
    delta_north_m: float
    delta_east_m: float


class GeoreferenceResponse(BaseModel):
    """Response body for POST /api/georeference."""

    lat: float
    lon: float
    steps: GeoreferenceSteps


class EvaluationPointResult(BaseModel):
    """Single ground-truth vs estimated point comparison."""

    id: str
    true_lat: float
    true_lon: float
    est_lat: float
    est_lon: float
    error_m: float


class GeorefEvaluationResponse(BaseModel):
    """Accuracy evaluation summary against the 10 m target."""

    count: int
    target_mean_m: float = 10.0
    mean_error_m: float
    median_error_m: float
    rmse_m: float
    p90_error_m: float
    max_error_m: float
    pct_under_10m: float
    meets_target: bool
    points: list[EvaluationPointResult]


class LatLon(BaseModel):
    """Geographic coordinate pair."""

    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)


class RouteRequest(BaseModel):
    """Request body for POST /api/route."""

    origin: LatLon
    destination: LatLon
    vehicle_type: VehicleType = "truck"


class RouteResponse(BaseModel):
    """Response body for POST /api/route."""

    reachable: bool
    vehicle_type: VehicleType
    distance_m: float | None = None
    travel_time_min: float | None = None
    coordinates: list[list[float]] = Field(default_factory=list)
    reason: str | None = None


class ScoringWeightsInput(BaseModel):
    """Optional custom scoring weights for POST /api/analysis/run."""

    damage: float = Field(0.35, ge=0.0, le=1.0)
    population_exposure: float = Field(0.30, ge=0.0, le=1.0)
    vulnerability: float = Field(0.15, ge=0.0, le=1.0)
    isolation: float = Field(0.20, ge=0.0, le=1.0)

    @field_validator("isolation")
    @classmethod
    def check_sum(cls, v: float, info) -> float:
        data = info.data
        total = (
            data.get("damage", 0.0)
            + data.get("population_exposure", 0.0)
            + data.get("vulnerability", 0.0)
            + v
        )
        if abs(total - 1.0) > 1e-6:
            raise ValueError("Scoring weights must sum to 1.0")
        return v


class AnalysisRunRequest(BaseModel):
    """Request body for POST /api/analysis/run."""

    weights: ScoringWeightsInput | None = None


class ZoneInfo(BaseModel):
    """Zone definition in scenario.json."""

    id: str
    name: str
    population: int = Field(..., ge=0)
    center_lat: float = Field(..., ge=-90.0, le=90.0)
    center_lon: float = Field(..., ge=-180.0, le=180.0)
    bbox: list[float] = Field(
        ..., min_length=4, max_length=4
    )  # [min_lon, min_lat, max_lon, max_lat]
    flooded_share: float = Field(..., ge=0.0, le=1.0)


class DataSourceMeta(BaseModel):
    """Metadata for a data source in scenario.json."""

    id: str
    name: str
    source_type: str
    timestamp: str
    status: str


class ScenarioData(BaseModel):
    """Top-level scenario metadata."""

    name: str
    description: str
    bbox: list[float] = Field(..., min_length=4, max_length=4)
    before_timestamp: str
    after_timestamp: str
    zones: list[ZoneInfo]
    data_sources: list[DataSourceMeta]


class DetectionProperties(BaseModel):
    """Properties of a detection GeoJSON feature."""

    id: str
    object_class: ObjectClass
    damage_level: DamageLevel
    confidence: float = Field(..., ge=0.0, le=1.0)
    bbox: list[float] = Field(..., min_length=4, max_length=4)
    frame_id: str
    timestamp: str
    source: Literal["uav", "satellite"]
    zone_id: str


class DetectionFeature(BaseModel):
    """GeoJSON Feature for a detection."""

    type: Literal["Feature"]
    geometry: dict
    properties: DetectionProperties


class DetectionCollection(BaseModel):
    """GeoJSON FeatureCollection of detections."""

    type: Literal["FeatureCollection"]
    features: list[DetectionFeature]


class FlightFrameMeta(BaseModel):
    """UAV frame metadata."""

    frame_id: str
    timestamp: str
    uav: UAVPose
    camera: CameraIntrinsics
    image_width: int = Field(..., gt=0)
    image_height: int = Field(..., gt=0)
    constellation: Literal["NAVIC", "GPS", "MULTI"] = "NAVIC"
    source: Literal["simulated", "nmea"] = "simulated"


class GnssParseRequest(BaseModel):
    """Request body for POST /api/gnss/parse."""

    sentence: str = Field(..., min_length=10, max_length=256)


class Facility(BaseModel):
    """Critical facility record."""

    id: str
    name: str
    facility_type: FacilityType
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    zone_id: str


class ResourceBase(BaseModel):
    """Response base and available units."""

    id: str
    name: str
    lat: float = Field(..., ge=-90.0, le=90.0)
    lon: float = Field(..., ge=-180.0, le=180.0)
    units: dict[str, int]


class GroundTruthPoint(BaseModel):
    """Known ground point for georeferencing accuracy evaluation."""

    id: str
    true_lat: float = Field(..., ge=-90.0, le=90.0)
    true_lon: float = Field(..., ge=-180.0, le=180.0)
    frame_id: str
