"""Multi-temporal satellite change detection for the scenario tiles.

The satellite tiles shipped with this demo are synthetic fixtures rendered from
the scenario geometry (see ``scripts/build_media.py``).  The change detection
itself is real: it compares the before/after RGB rasters, extracts water-like
pixels, and reports the new water extent, per-zone exposure and a GeoJSON grid
of changed blocks.

Nothing in this module performs network I/O, so it is safe to cache the result
for the lifetime of the process.
"""

from __future__ import annotations

import io
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from app.config import settings
from app.core.georeference import haversine_m
from app.core.water import mask_share, water_mask

SATELLITE_DIR = settings.data_dir / "satellite"
BEFORE_PATH = SATELLITE_DIR / "before.jpg"
AFTER_PATH = SATELLITE_DIR / "after.jpg"

# A block is emitted as a change polygon when at least this share of it became
# new water. 30 px blocks at 1200 px produce at most a few hundred features.
CHANGE_BLOCK_PX = 30
CHANGE_BLOCK_THRESHOLD = 0.25


@dataclass(frozen=True)
class SatelliteAnalysis:
    """Computed before/after change analysis and the rendered overlay."""

    stats: dict[str, Any]
    zones: list[dict[str, Any]]
    change_geojson: dict[str, Any]
    overlay_png: bytes


def _mask_share(mask: np.ndarray) -> float:
    return mask_share(mask)


def _zone_slice(
    zone_bbox: list[float], bbox: list[float], width: int, height: int
) -> tuple[slice, slice]:
    """Convert a geographic zone bbox to pixel slices clipped to the raster."""
    min_lon, min_lat, max_lon, max_lat = bbox
    z_min_lon, z_min_lat, z_max_lon, z_max_lat = zone_bbox

    x0 = round((z_min_lon - min_lon) / (max_lon - min_lon) * width)
    x1 = round((z_max_lon - min_lon) / (max_lon - min_lon) * width)
    y0 = round((max_lat - z_max_lat) / (max_lat - min_lat) * height)
    y1 = round((max_lat - z_min_lat) / (max_lat - min_lat) * height)

    x0, x1 = max(0, min(width, x0)), max(0, min(width, x1))
    y0, y1 = max(0, min(height, y0)), max(0, min(height, y1))
    if x1 <= x0:
        x1 = min(width, x0 + 1)
    if y1 <= y0:
        y1 = min(height, y0 + 1)
    return slice(y0, y1), slice(x0, x1)


def _pixel_area_m2(bbox: list[float], width: int, height: int) -> float:
    """Approximate ground area of a pixel for the scenario bounding box."""
    min_lon, min_lat, max_lon, max_lat = bbox
    center_lat = (min_lat + max_lat) / 2.0
    center_lon = (min_lon + max_lon) / 2.0
    width_m = haversine_m(center_lat, min_lon, center_lat, max_lon)
    height_m = haversine_m(min_lat, center_lon, max_lat, center_lon)
    return (width_m * height_m) / max(1, width * height)


def _render_overlay(
    before_water: np.ndarray,
    after_water: np.ndarray,
    new_water: np.ndarray,
    changed_land: np.ndarray,
) -> bytes:
    """Render a transparent PNG highlighting existing water, new water, and changed land."""
    h, w = new_water.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)

    rgba[before_water] = [37, 99, 235, 70]
    rgba[changed_land] = [245, 158, 11, 110]
    rgba[new_water] = [220, 38, 38, 190]

    buf = io.BytesIO()
    Image.fromarray(rgba, mode="RGBA").save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def _change_geojson(
    new_water: np.ndarray,
    bbox: list[float],
    width: int,
    height: int,
    pixel_area_m2: float,
) -> dict[str, Any]:
    """Emit conservative change blocks as a GeoJSON FeatureCollection."""
    min_lon, min_lat, max_lon, max_lat = bbox
    features: list[dict[str, Any]] = []
    block = CHANGE_BLOCK_PX

    for y in range(0, height, block):
        for x in range(0, width, block):
            chunk = new_water[y : y + block, x : x + block]
            share = _mask_share(chunk)
            if share < CHANGE_BLOCK_THRESHOLD:
                continue
            x1 = min(width, x + block)
            y1 = min(height, y + block)
            lon0 = min_lon + (x / width) * (max_lon - min_lon)
            lon1 = min_lon + (x1 / width) * (max_lon - min_lon)
            lat0 = max_lat - (y1 / height) * (max_lat - min_lat)
            lat1 = max_lat - (y / height) * (max_lat - min_lat)
            features.append(
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [
                            [
                                [lon0, lat0],
                                [lon1, lat0],
                                [lon1, lat1],
                                [lon0, lat1],
                                [lon0, lat0],
                            ]
                        ],
                    },
                    "properties": {
                        "block": f"b-{x // block}-{y // block}",
                        "change_type": "new_water",
                        "new_water_share": round(share, 3),
                        "area_km2": round(
                            share * chunk.size * pixel_area_m2 / 1_000_000.0, 5
                        ),
                    },
                }
            )

    return {"type": "FeatureCollection", "features": features}


def analyse_satellite(
    before_path: Path,
    after_path: Path,
    bbox: list[float],
    zones: list[dict[str, Any]],
    before_timestamp: str,
    after_timestamp: str,
) -> SatelliteAnalysis:
    """Compare two RGB rasters and build statistics, per-zone exposure and GeoJSON."""
    with Image.open(before_path) as before_img:
        before = np.asarray(before_img.convert("RGB"))
    with Image.open(after_path) as after_img:
        after = np.asarray(after_img.convert("RGB"))

    if before.shape != after.shape:
        raise ValueError("Before and after satellite tiles must have the same shape.")

    height, width = before.shape[:2]
    before_water = water_mask(before)
    after_water = water_mask(after)
    new_water = after_water & ~before_water

    # Land that changed materially but is not water (e.g. debris, bare soil).
    rgb_delta = np.abs(after.astype(np.int16) - before.astype(np.int16)).mean(axis=2)
    changed_land = (rgb_delta > 28) & ~after_water & ~new_water

    pixel_m2 = _pixel_area_m2(bbox, width, height)
    total_km2 = width * height * pixel_m2 / 1_000_000.0
    before_water_km2 = float(before_water.sum()) * pixel_m2 / 1_000_000.0
    after_water_km2 = float(after_water.sum()) * pixel_m2 / 1_000_000.0
    new_water_km2 = float(new_water.sum()) * pixel_m2 / 1_000_000.0
    changed_land_km2 = float(changed_land.sum()) * pixel_m2 / 1_000_000.0

    zone_rows: list[dict[str, Any]] = []
    for zone in zones:
        ys, xs = _zone_slice(zone["bbox"], bbox, width, height)
        z_before = before_water[ys, xs]
        z_after = after_water[ys, xs]
        z_new = new_water[ys, xs]
        zone_pixels = z_new.size
        zone_area_km2 = zone_pixels * pixel_m2 / 1_000_000.0
        zone_rows.append(
            {
                "zone_id": zone["id"],
                "zone_name": zone["name"],
                "before_water_share": round(_mask_share(z_before), 4),
                "after_water_share": round(_mask_share(z_after), 4),
                "new_water_share": round(_mask_share(z_new), 4),
                "new_water_km2": round(float(z_new.sum()) * pixel_m2 / 1_000_000.0, 4),
                "area_km2": round(zone_area_km2, 4),
                "reported_flooded_share": zone.get("flooded_share"),
            }
        )

    change_geojson = _change_geojson(new_water, bbox, width, height, pixel_m2)
    stats = {
        "before_timestamp": before_timestamp,
        "after_timestamp": after_timestamp,
        "bbox": bbox,
        "image_width": width,
        "image_height": height,
        "scenario_area_km2": round(total_km2, 4),
        "before_water_km2": round(before_water_km2, 4),
        "after_water_km2": round(after_water_km2, 4),
        "new_water_km2": round(new_water_km2, 4),
        "changed_land_km2": round(changed_land_km2, 4),
        "before_water_pct": round(_mask_share(before_water) * 100.0, 2),
        "after_water_pct": round(_mask_share(after_water) * 100.0, 2),
        "changed_pct": round(
            (_mask_share(new_water) + _mask_share(changed_land)) * 100.0, 2
        ),
        "detection_method": "RGB water-index extraction + temporal differencing on synthetic satellite tiles",
        "change_features": len(change_geojson["features"]),
    }

    return SatelliteAnalysis(
        stats=stats,
        zones=zone_rows,
        change_geojson=change_geojson,
        overlay_png=_render_overlay(before_water, after_water, new_water, changed_land),
    )


@lru_cache(maxsize=1)
def load_satellite_analysis() -> SatelliteAnalysis:
    """Compute live pixel-wise flood change from before/after satellite tiles."""
    # Deliverable 3: real differencing is applied to deliberately synthetic satellite tiles.
    """Load the bundled satellite pair and compute the analysis once per process."""
    if not BEFORE_PATH.is_file() or not AFTER_PATH.is_file():
        raise FileNotFoundError(
            "Satellite fixtures are not bundled. Run scripts/build_media.py."
        )

    scenario_path = settings.data_dir / "scenario.json"
    with scenario_path.open("r", encoding="utf-8") as fh:
        scenario = json.load(fh)

    return analyse_satellite(
        BEFORE_PATH,
        AFTER_PATH,
        scenario["bbox"],
        scenario["zones"],
        scenario["before_timestamp"],
        scenario["after_timestamp"],
    )


def clear_cache() -> None:
    """Clear the cached analysis (used by tests and the fixture builder)."""
    load_satellite_analysis.cache_clear()
