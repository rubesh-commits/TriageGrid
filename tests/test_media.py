"""Tests for satellite change analysis, UAV frame serving, and rendered media."""

from fastapi.testclient import TestClient

from app.core.satellite import AFTER_PATH, BEFORE_PATH, load_satellite_analysis
from app.main import create_app


def test_satellite_analysis_matches_scenario_geometry():
    analysis = load_satellite_analysis()
    stats = analysis.stats
    assert stats["image_width"] == stats["image_height"] == 1200
    assert stats["after_water_km2"] > stats["before_water_km2"]
    assert 0 < stats["new_water_km2"] < stats["scenario_area_km2"]
    assert len(analysis.zones) == 6
    assert analysis.change_geojson["type"] == "FeatureCollection"
    assert len(analysis.change_geojson["features"]) > 0

    # Each zone's image-derived new-water share should track the scenario value.
    for zone in analysis.zones:
        assert 0.0 <= zone["new_water_share"] <= 1.0
        assert abs(zone["new_water_share"] - zone["reported_flooded_share"]) < 0.2


def test_satellite_endpoints():
    with TestClient(create_app()) as client:
        stats = client.get("/api/satellite")
        assert stats.status_code == 200
        body = stats.json()
        assert body["before_url"] == "/api/satellite/before"
        assert len(body["zones"]) == 6

        before = client.get("/api/satellite/before")
        after = client.get("/api/satellite/after")
        overlay = client.get("/api/satellite/change.png")
        change = client.get("/api/satellite/change.geojson")

        assert before.status_code == after.status_code == 200
        assert before.headers["content-type"].startswith("image/jpeg")
        assert after.headers["content-type"].startswith("image/jpeg")
        assert overlay.status_code == 200
        assert overlay.headers["content-type"] == "image/png"
        assert change.headers["content-type"].startswith("application/geo+json")
        assert change.json()["type"] == "FeatureCollection"


def test_frame_image_endpoint_serves_bundled_frames_only():
    with TestClient(create_app()) as client:
        ok = client.get("/api/frames/uav-f-0001")
        assert ok.status_code == 200
        assert ok.headers["content-type"].startswith("image/webp")
        assert len(ok.content) > 10_000

        missing_image = client.get("/api/frames/uav-f-0006")
        assert missing_image.status_code == 404

        unknown = client.get("/api/frames/not-a-frame")
        assert unknown.status_code == 404


def test_scenario_reports_image_availability():
    with TestClient(create_app()) as client:
        body = client.get("/api/scenario").json()
        available = [f for f in body["flight_metadata"] if f["image_available"]]
        assert {f["frame_id"] for f in available} == {
            "uav-f-0001",
            "uav-f-0002",
            "uav-f-0003",
            "uav-f-0004",
            "uav-f-0005",
        }
        assert len(body["flight_metadata"]) == 12


def test_annotated_video_endpoint():
    with TestClient(create_app()) as client:
        resp = client.get("/api/media/annotated_video")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "video/mp4"
        assert len(resp.content) > 10_000
        assert resp.content[4:8] == b"ftyp"


def test_satellite_fixtures_exist():
    assert BEFORE_PATH.is_file()
    assert AFTER_PATH.is_file()
