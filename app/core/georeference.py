"""Pixel-to-ground georeferencing using pinhole camera model and NED frame."""

from __future__ import annotations

import math

import numpy as np

from app.schemas import CameraIntrinsics, GeoreferenceSteps, UAVPose

EARTH_RADIUS_M = 6_378_137.0


def pixel_to_ground(
    u: float,
    v: float,
    uav: UAVPose,
    camera: CameraIntrinsics,
) -> tuple[float, float, GeoreferenceSteps]:
    """Project an image pixel (u, v) onto the flat ground plane.

    Uses OpenCV camera frame (x right, y down, z forward) and local NED world frame.
    Raises ValueError if the ray points at or above the horizon (d_D <= 0).
    """
    a = (u - camera.cx) / camera.fx
    b = (v - camera.cy) / camera.fy

    psi = math.radians(uav.heading_deg)
    p = math.radians(uav.pitch_deg)

    cos_p, sin_p = math.cos(p), math.sin(p)
    cos_psi, sin_psi = math.cos(psi), math.sin(psi)

    forward = (cos_p * cos_psi, cos_p * sin_psi, sin_p)
    right = (-sin_psi, cos_psi, 0.0)
    down = (-sin_p * cos_psi, -sin_p * sin_psi, cos_p)

    d_n = a * right[0] + b * down[0] + forward[0]
    d_e = a * right[1] + b * down[1] + forward[1]
    d_d = a * right[2] + b * down[2] + forward[2]

    if d_d <= 0.0:
        raise ValueError(
            "Ray points at or above the horizon and does not intersect the ground."
        )

    t = uav.height_m / d_d
    delta_n = t * d_n
    delta_e = t * d_e

    lat_rad = math.radians(uav.lat)
    lat = uav.lat + math.degrees(delta_n / EARTH_RADIUS_M)
    lon = uav.lon + math.degrees(delta_e / (EARTH_RADIUS_M * math.cos(lat_rad)))

    steps = GeoreferenceSteps(
        a=round(a, 6),
        b=round(b, 6),
        ray_ned=[round(d_n, 6), round(d_e, 6), round(d_d, 6)],
        scale_t=round(t, 4),
        delta_north_m=round(delta_n, 4),
        delta_east_m=round(delta_e, 4),
    )
    return lat, lon, steps


def ground_to_pixel(
    lat: float,
    lon: float,
    uav: UAVPose,
    camera: CameraIntrinsics,
) -> tuple[float, float]:
    """Project a ground (lat, lon) point into image pixel coordinates (u, v)."""
    lat_rad = math.radians(uav.lat)
    delta_n = math.radians(lat - uav.lat) * EARTH_RADIUS_M
    delta_e = math.radians(lon - uav.lon) * EARTH_RADIUS_M * math.cos(lat_rad)
    delta_d = uav.height_m

    psi = math.radians(uav.heading_deg)
    p = math.radians(uav.pitch_deg)
    cos_p, sin_p = math.cos(p), math.sin(p)
    cos_psi, sin_psi = math.cos(psi), math.sin(psi)

    # Orthonormal basis vectors in NED
    right = (-sin_psi, cos_psi, 0.0)
    down = (-sin_p * cos_psi, -sin_p * sin_psi, cos_p)
    forward = (cos_p * cos_psi, cos_p * sin_psi, sin_p)

    x_cam = delta_n * right[0] + delta_e * right[1] + delta_d * right[2]
    y_cam = delta_n * down[0] + delta_e * down[1] + delta_d * down[2]
    z_cam = delta_n * forward[0] + delta_e * forward[1] + delta_d * forward[2]

    if z_cam <= 0.0:
        raise ValueError("Ground point is behind the camera.")

    u = camera.cx + camera.fx * (x_cam / z_cam)
    v = camera.cy + camera.fy * (y_cam / z_cam)
    return u, v


def georeference_batch(
    u: np.ndarray,
    v: np.ndarray,
    uav_lat: np.ndarray,
    uav_lon: np.ndarray,
    height_m: np.ndarray,
    heading_deg: np.ndarray,
    pitch_deg: np.ndarray,
    fx: float,
    fy: float,
    cx: float,
    cy: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Vectorised batch georeferencing for edge-optimised throughput."""
    a = (u - cx) / fx
    b = (v - cy) / fy

    psi = np.radians(heading_deg)
    p = np.radians(pitch_deg)

    cos_p, sin_p = np.cos(p), np.sin(p)
    cos_psi, sin_psi = np.cos(psi), np.sin(psi)

    d_n = a * (-sin_psi) + b * (-sin_p * cos_psi) + cos_p * cos_psi
    d_e = a * cos_psi + b * (-sin_p * sin_psi) + cos_p * sin_psi
    d_d = b * cos_p + sin_p

    if np.any(d_d <= 0.0):
        raise ValueError("One or more rays point at or above the horizon.")

    t = height_m / d_d
    delta_n = t * d_n
    delta_e = t * d_e

    lat_rad = np.radians(uav_lat)
    out_lat = uav_lat + np.degrees(delta_n / EARTH_RADIUS_M)
    out_lon = uav_lon + np.degrees(delta_e / (EARTH_RADIUS_M * np.cos(lat_rad)))
    return out_lat, out_lon


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in metres between two WGS84 points."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)

    sin_dphi = math.sin(dphi / 2.0)
    sin_dlambda = math.sin(dlambda / 2.0)
    a = (
        sin_dphi * sin_dphi
        + math.cos(phi1) * math.cos(phi2) * sin_dlambda * sin_dlambda
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_M * c
