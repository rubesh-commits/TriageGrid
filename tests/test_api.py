"""Tests for FastAPI endpoints in app/api/routes.py."""

from fastapi.testclient import TestClient

from app.main import create_app


def test_api_endpoints():
    with TestClient(create_app()) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/api/scenario").status_code == 200
        assert client.get("/api/roads").status_code == 200
        assert client.get("/api/facilities").status_code == 200
        assert client.get("/api/resources").status_code == 200

        georef = client.post(
            "/api/georeference",
            json={
                "uav": {
                    "lat": 12.98,
                    "lon": 80.22,
                    "height_m": 80,
                    "heading_deg": 0,
                    "pitch_deg": 90,
                },
                "camera": {"fx": 1400, "fy": 1400, "cx": 960, "cy": 540},
                "pixel": {"u": 960, "v": 400},
            },
        )
        assert georef.status_code == 200
        assert georef.json()["lat"] > 12.98

        bad = client.post(
            "/api/georeference",
            json={
                "uav": {
                    "lat": 999,
                    "lon": 80.22,
                    "height_m": 80,
                    "heading_deg": 0,
                    "pitch_deg": 90,
                }
            },
        )
        assert bad.status_code == 422

        ev = client.get("/api/georeference/evaluation")
        assert ev.status_code == 200
        assert ev.json()["meets_target"] is True

        route = client.post(
            "/api/route",
            json={
                "origin": {"lat": 12.972, "lon": 80.207},
                "destination": {"lat": 12.98, "lon": 80.2125},
                "vehicle_type": "truck",
            },
        )
        assert route.status_code == 200
        assert "reachable" in route.json()

        analysis = client.post("/api/analysis/run")
        assert analysis.status_code == 200
        assert len(analysis.json()["trace"]) == 5

        assert "FeatureCollection" in client.get("/api/export/detections.geojson").text
        assert "object_class" in client.get("/api/export/detections.csv").text
