"""Georeferencing accuracy evaluation against the 10 m mean positional error target."""

from __future__ import annotations

import math

import numpy as np

from app.config import settings
from app.core.georeference import (
    EARTH_RADIUS_M,
    ground_to_pixel,
    haversine_m,
    pixel_to_ground,
)
from app.schemas import (
    EvaluationPointResult,
    FlightFrameMeta,
    GeorefEvaluationResponse,
    GroundTruthPoint,
    UAVPose,
)


def evaluate_georeferencing(
    ground_truth: list[GroundTruthPoint],
    frames_by_id: dict[str, FlightFrameMeta],
    seed: int | None = None,
    noise_horiz_m: float | None = None,
    noise_height_m: float | None = None,
    noise_heading_deg: float | None = None,
    noise_pitch_deg: float | None = None,
    noise_pixel_px: float | None = None,
) -> GeorefEvaluationResponse:
    """Evaluate georeferencing accuracy by projecting truth to pixel, injecting noise, and re-projecting."""
    rng = np.random.default_rng(settings.georef_eval_seed if seed is None else seed)
    s_horiz = settings.georef_noise_horiz_m if noise_horiz_m is None else noise_horiz_m
    s_height = settings.georef_noise_height_m if noise_height_m is None else noise_height_m
    s_head = settings.georef_noise_heading_deg if noise_heading_deg is None else noise_heading_deg
    s_pitch = settings.georef_noise_pitch_deg if noise_pitch_deg is None else noise_pitch_deg
    s_px = settings.georef_noise_pixel_px if noise_pixel_px is None else noise_pixel_px

    results: list[EvaluationPointResult] = []
    errors: list[float] = []

    for pt in ground_truth:
        frame = frames_by_id[pt.frame_id]
        u_true, v_true = ground_to_pixel(pt.true_lat, pt.true_lon, frame.uav, frame.camera)

        # Inject realistic sensor & pixel noise
        dn = rng.normal(0.0, s_horiz)
        de = rng.normal(0.0, s_horiz)
        lat_rad = math.radians(frame.uav.lat)
        noisy_lat = frame.uav.lat + math.degrees(dn / EARTH_RADIUS_M)
        noisy_lon = frame.uav.lon + math.degrees(de / (EARTH_RADIUS_M * math.cos(lat_rad)))
        noisy_h = max(5.0, frame.uav.height_m + float(rng.normal(0.0, s_height)))
        noisy_head = frame.uav.heading_deg + float(rng.normal(0.0, s_head))
        noisy_pitch = float(np.clip(frame.uav.pitch_deg + rng.normal(0.0, s_pitch), 10.0, 90.0))

        noisy_u = u_true + float(rng.normal(0.0, s_px))
        noisy_v = v_true + float(rng.normal(0.0, s_px))

        noisy_uav = UAVPose(
            lat=noisy_lat,
            lon=noisy_lon,
            height_m=noisy_h,
            heading_deg=noisy_head,
            pitch_deg=noisy_pitch,
        )
        est_lat, est_lon, _ = pixel_to_ground(noisy_u, noisy_v, noisy_uav, frame.camera)
        err_m = haversine_m(pt.true_lat, pt.true_lon, est_lat, est_lon)

        errors.append(err_m)
        results.append(
            EvaluationPointResult(
                id=pt.id,
                true_lat=round(pt.true_lat, 7),
                true_lon=round(pt.true_lon, 7),
                est_lat=round(est_lat, 7),
                est_lon=round(est_lon, 7),
                error_m=round(err_m, 3),
            )
        )

    arr = np.array(errors, dtype=float)
    mean_err = float(np.mean(arr))
    return GeorefEvaluationResponse(
        count=len(results),
        target_mean_m=10.0,
        mean_error_m=round(mean_err, 3),
        median_error_m=round(float(np.median(arr)), 3),
        rmse_m=round(float(np.sqrt(np.mean(arr**2))), 3),
        p90_error_m=round(float(np.percentile(arr, 90)), 3),
        max_error_m=round(float(np.max(arr)), 3),
        pct_under_10m=round(float(np.mean(arr < 10.0) * 100.0), 2),
        meets_target=mean_err < 10.0,
        points=results,
    )
