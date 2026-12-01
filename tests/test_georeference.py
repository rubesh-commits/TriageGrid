"""Tests for app/core/georeference.py."""

import numpy as np
import pytest

from app.core.georeference import georeference_batch, haversine_m, pixel_to_ground
from app.schemas import CameraIntrinsics, UAVPose


def test_nadir_principal_point():
    uav = UAVPose(lat=12.98, lon=80.22, height_m=80.0, heading_deg=0.0, pitch_deg=90.0)
    cam = CameraIntrinsics(fx=1400.0, fy=1400.0, cx=960.0, cy=540.0)
    lat, lon, steps = pixel_to_ground(960.0, 540.0, uav, cam)
    assert abs(lat - 12.98) < 1e-9
    assert abs(lon - 80.22) < 1e-9
    assert abs(steps.delta_north_m) < 1e-6
    assert abs(steps.delta_east_m) < 1e-6


def test_nadir_north_offset():
    uav = UAVPose(lat=12.98, lon=80.22, height_m=80.0, heading_deg=0.0, pitch_deg=90.0)
    cam = CameraIntrinsics(fx=1400.0, fy=1400.0, cx=960.0, cy=540.0)
    # Pixel above center (v < cy) -> north of UAV when heading=0
    lat, lon, steps = pixel_to_ground(960.0, 400.0, uav, cam)
    assert lat > 12.98
    assert abs(lon - 80.22) < 1e-9
    assert steps.delta_north_m > 0


def test_heading_rotation_east():
    uav = UAVPose(lat=12.98, lon=80.22, height_m=80.0, heading_deg=90.0, pitch_deg=90.0)
    cam = CameraIntrinsics(fx=1400.0, fy=1400.0, cx=960.0, cy=540.0)
    _lat, lon, steps = pixel_to_ground(960.0, 400.0, uav, cam)
    assert lon > 80.22
    assert steps.delta_east_m > 0


def test_horizon_ray_rejected():
    uav = UAVPose(lat=12.98, lon=80.22, height_m=80.0, heading_deg=0.0, pitch_deg=5.0)
    cam = CameraIntrinsics(fx=1400.0, fy=1400.0, cx=960.0, cy=540.0)
    with pytest.raises(ValueError, match="horizon"):
        pixel_to_ground(960.0, 0.0, uav, cam)


def test_batch_matches_scalar():
    uav = UAVPose(lat=12.98, lon=80.22, height_m=90.0, heading_deg=45.0, pitch_deg=75.0)
    cam = CameraIntrinsics(fx=1400.0, fy=1400.0, cx=960.0, cy=540.0)
    lat_s, lon_s, _ = pixel_to_ground(1100.0, 420.0, uav, cam)

    lat_b, lon_b = georeference_batch(
        np.array([1100.0]),
        np.array([420.0]),
        np.array([90.0]),
        np.array([80.22]),
        np.array([90.0]),
        np.array([45.0]),
        np.array([75.0]),
        cam.fx,
        cam.fy,
        cam.cx,
        cam.cy,
    )
    # Note: uav_lat was 12.98 in scalar
    lat_b, lon_b = georeference_batch(
        np.array([1100.0]),
        np.array([420.0]),
        np.array([12.98]),
        np.array([80.22]),
        np.array([90.0]),
        np.array([45.0]),
        np.array([75.0]),
        cam.fx,
        cam.fy,
        cam.cx,
        cam.cy,
    )
    assert abs(float(lat_b[0]) - lat_s) < 1e-9
    assert abs(float(lon_b[0]) - lon_s) < 1e-9
    assert haversine_m(12.98, 80.22, lat_s, lon_s) > 0
