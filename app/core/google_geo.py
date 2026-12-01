"""Google Places API (New) and Elevation API client with caching, retries, and synthetic fallback."""

from __future__ import annotations

from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.config import settings
from app.schemas import Facility

PLACES_URL = "https://places.googleapis.com/v1/places:searchNearby"
ELEVATION_URL = "https://maps.googleapis.com/maps/api/elevation/json"


class GooglePlaceLocation(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)


class GooglePlaceItem(BaseModel):
    id: str
    displayName: dict[str, Any]
    location: GooglePlaceLocation
    types: list[str] = Field(default_factory=list)


class GoogleElevationResult(BaseModel):
    elevation: float


class GoogleGeoClient:
    """Server-side Google Maps Platform client with in-memory cache and fallback."""

    def __init__(
        self, api_key: str | None = None, timeout_s: float = 5.0, max_retries: int = 2
    ) -> None:
        self.api_key = (
            api_key if api_key is not None else settings.google_maps_api_key
        ).strip()
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self._places_cache: dict[str, list[dict]] = {}
        self._elev_cache: dict[tuple[float, float], float] = {}

    def fetch_nearby_facilities(
        self,
        center_lat: float,
        center_lon: float,
        radius_m: float,
        fallback_facilities: list[Facility],
    ) -> dict[str, Any]:
        """Query Places API (New) Nearby Search; fall back to synthetic fixtures on missing key or error."""
        cache_key = f"{center_lat:.4f},{center_lon:.4f},{radius_m:.0f}"
        if cache_key in self._places_cache:
            return {
                "fallback": False,
                "source_label": "Google Places API (New)",
                "facilities": self._places_cache[cache_key],
            }

        if not self.api_key:
            return {
                "fallback": True,
                "source_label": "fallback: illustrative data",
                "facilities": [f.model_dump() for f in fallback_facilities],
            }

        payload = {
            "includedTypes": ["hospital", "fire_station", "police", "school"],
            "maxResultCount": 20,
            "locationRestriction": {
                "circle": {
                    "center": {"latitude": center_lat, "longitude": center_lon},
                    "radius": radius_m,
                }
            },
        }
        headers = {
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": "places.id,places.displayName,places.location,places.types",
        }

        for _ in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_s) as client:
                    resp = client.post(PLACES_URL, json=payload, headers=headers)
                    resp.raise_for_status()
                    raw_places = resp.json().get("places", [])
                parsed: list[dict] = []
                for item in raw_places:
                    p = GooglePlaceItem.model_validate(item)
                    ftype = (
                        "hospital"
                        if "hospital" in p.types
                        else "school"
                        if "school" in p.types
                        else "shelter"
                    )
                    parsed.append(
                        {
                            "id": p.id,
                            "name": str(p.displayName.get("text", "Facility")),
                            "facility_type": ftype,
                            "lat": p.location.latitude,
                            "lon": p.location.longitude,
                            "zone_id": "zone-01",
                        }
                    )
                self._places_cache[cache_key] = parsed
                return {
                    "fallback": False,
                    "source_label": "Google Places API (New)",
                    "facilities": parsed,
                }
            except (httpx.HTTPError, ValueError):
                pass

        return {
            "fallback": True,
            "source_label": "fallback: illustrative data",
            "facilities": [f.model_dump() for f in fallback_facilities],
        }

    def fetch_ground_elevation_m(
        self, lat: float, lon: float, default_m: float = 0.0
    ) -> float:
        """Query Elevation API for ground elevation in metres; return default_m on failure/missing key."""
        key = (round(lat, 5), round(lon, 5))
        if key in self._elev_cache:
            return self._elev_cache[key]
        if not self.api_key:
            return default_m

        for _ in range(self.max_retries + 1):
            try:
                with httpx.Client(timeout=self.timeout_s) as client:
                    resp = client.get(
                        ELEVATION_URL,
                        params={"locations": f"{lat},{lon}", "key": self.api_key},
                    )
                    resp.raise_for_status()
                    results = resp.json().get("results", [])
                    if results:
                        elev = GoogleElevationResult.model_validate(
                            results[0]
                        ).elevation
                        self._elev_cache[key] = elev
                        return elev
            except (httpx.HTTPError, ValueError):
                pass
        return default_m
