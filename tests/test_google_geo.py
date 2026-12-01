"""Tests for app/core/google_geo.py with mocked HTTP client (no network)."""

from unittest.mock import MagicMock, patch

from app.core.google_geo import GoogleGeoClient
from app.schemas import Facility


def _fallback() -> list[Facility]:
    return [
        Facility(
            id="f1",
            name="Fallback Hospital",
            facility_type="hospital",
            lat=12.98,
            lon=80.22,
            zone_id="zone-01",
        )
    ]


def test_missing_key_falls_back_to_illustrative_data():
    client = GoogleGeoClient(api_key="")
    res = client.fetch_nearby_facilities(12.98, 80.22, 1500.0, _fallback())
    assert res["fallback"] is True
    assert res["source_label"] == "fallback: illustrative data"
    assert len(res["facilities"]) == 1
    assert client.fetch_ground_elevation_m(12.98, 80.22, default_m=12.0) == 12.0


def test_mocked_google_places_and_elevation():
    mock_places_resp = MagicMock()
    mock_places_resp.raise_for_status.return_value = None
    mock_places_resp.json.return_value = {
        "places": [
            {
                "id": "g-1",
                "displayName": {"text": "City Hospital"},
                "location": {"latitude": 12.981, "longitude": 80.221},
                "types": ["hospital"],
            }
        ]
    }
    mock_elev_resp = MagicMock()
    mock_elev_resp.raise_for_status.return_value = None
    mock_elev_resp.json.return_value = {"results": [{"elevation": 14.5}]}

    with patch("app.core.google_geo.httpx.Client") as mock_http:
        inst = mock_http.return_value.__enter__.return_value
        inst.post.return_value = mock_places_resp
        inst.get.return_value = mock_elev_resp

        client = GoogleGeoClient(api_key="test-key")
        res = client.fetch_nearby_facilities(12.98, 80.22, 1500.0, _fallback())
        assert res["fallback"] is False
        assert res["facilities"][0]["name"] == "City Hospital"

        elev = client.fetch_ground_elevation_m(12.98, 80.22)
        assert elev == 14.5


def test_google_facilities_endpoint_disabled_without_key():
    from fastapi.testclient import TestClient

    from app.main import create_app

    with TestClient(create_app()) as client:
        resp = client.get("/api/google/facilities")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "disabled"
        assert body["fallback"] is True
        assert body["source_label"] == "fallback: illustrative data"
        assert len(body["facilities"]) > 0
