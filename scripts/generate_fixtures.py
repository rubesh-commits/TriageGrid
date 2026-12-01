"""Seeded synthetic scenario data generator for TriageGrid."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from app.core.georeference import pixel_to_ground
from app.schemas import CameraIntrinsics, UAVPose

DATA_DIR = Path(__file__).resolve().parent.parent / "app" / "data"


def generate(seed: int = 42, out_dir: Path = DATA_DIR) -> None:
    """Generate deterministic scenario fixtures in out_dir."""
    rng = np.random.default_rng(seed)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 3 km x 3 km urban flood area around (12.985, 80.220)
    min_lon, min_lat = 80.205, 12.970
    max_lon, max_lat = 80.235, 13.000

    zones = [
        {
            "id": "zone-01",
            "name": "North-West Industrial",
            "population": 1800,
            "center_lat": 12.9925,
            "center_lon": 80.2125,
            "bbox": [80.205, 12.985, 80.220, 13.000],
            "flooded_share": 0.25,
        },
        {
            "id": "zone-02",
            "name": "North-East Riverfront",
            "population": 4200,
            "center_lat": 12.9925,
            "center_lon": 80.2275,
            "bbox": [80.220, 12.985, 80.235, 13.000],
            "flooded_share": 0.72,
        },
        {
            "id": "zone-03",
            "name": "Central Market",
            "population": 5600,
            "center_lat": 12.9800,
            "center_lon": 80.2125,
            "bbox": [80.205, 12.975, 80.220, 12.985],
            "flooded_share": 0.55,
        },
        {
            "id": "zone-04",
            "name": "Central-East Lowlands",
            "population": 3900,
            "center_lat": 12.9800,
            "center_lon": 80.2275,
            "bbox": [80.220, 12.975, 80.235, 12.985],
            "flooded_share": 0.80,
        },
        {
            "id": "zone-05",
            "name": "South-West Residential",
            "population": 2400,
            "center_lat": 12.9725,
            "center_lon": 80.2125,
            "bbox": [80.205, 12.970, 80.220, 12.975],
            "flooded_share": 0.15,
        },
        {
            "id": "zone-06",
            "name": "South-East Transit Hub",
            "population": 3100,
            "center_lat": 12.9725,
            "center_lon": 80.2275,
            "bbox": [80.220, 12.970, 80.235, 12.975],
            "flooded_share": 0.40,
        },
    ]

    scenario = {
        "name": "Adyar-South Urban Flood (Synthetic)",
        "description": "Illustrative 3 km x 3 km urban flood scenario with multi-temporal satellite/UAV fixtures.",
        "bbox": [min_lon, min_lat, max_lon, max_lat],
        "before_timestamp": "2026-11-28T06:00:00Z",
        "after_timestamp": "2026-12-01T06:45:00Z",
        "zones": zones,
        "data_sources": [
            {
                "id": "src-sat-before",
                "name": "Satellite Pre-Event Optical",
                "source_type": "satellite",
                "timestamp": "2026-11-28T06:00:00Z",
                "status": "simulated_fixture",
            },
            {
                "id": "src-sat-after",
                "name": "Satellite Post-Event Optical",
                "source_type": "satellite",
                "timestamp": "2026-12-01T06:15:00Z",
                "status": "simulated_fixture",
            },
            {
                "id": "src-uav-survey",
                "name": "UAV Corridor Survey (12 frames)",
                "source_type": "uav",
                "timestamp": "2026-12-01T06:42:10Z",
                "status": "simulated_fixture",
            },
            {
                "id": "src-osm-roads",
                "name": "Road Network & Critical Facilities",
                "source_type": "gis",
                "timestamp": "2026-12-01T06:30:00Z",
                "status": "illustrative_osm_compatible",
            },
        ],
    }

    # Flight metadata: 12 UAV frames covering the 6 zones
    camera = {"fx": 1400.0, "fy": 1400.0, "cx": 960.0, "cy": 540.0}
    cam_model = CameraIntrinsics(**camera)
    flight_metadata = []
    for i in range(12):
        z = zones[i % len(zones)]
        lat = z["center_lat"] + float(rng.uniform(-0.002, 0.002))
        lon = z["center_lon"] + float(rng.uniform(-0.002, 0.002))
        flight_metadata.append(
            {
                "frame_id": f"uav-f-{i + 1:04d}",
                "timestamp": f"2026-12-01T06:{40 + i // 2:02d}:{(i % 2) * 30:02d}Z",
                "uav": {
                    "lat": round(lat, 6),
                    "lon": round(lon, 6),
                    "height_m": round(float(rng.uniform(75.0, 105.0)), 1),
                    "heading_deg": round(float((i * 30) % 360), 1),
                    "pitch_deg": round(float(rng.uniform(70.0, 90.0)), 1),
                },
                "camera": camera,
                "image_width": 1920,
                "image_height": 1080,
                "constellation": "NAVIC",
                "source": "simulated",
            }
        )

    # Detections: 60 georeferenced detections consistent with camera model
    classes = ["building", "person", "vehicle", "flooded_area", "road_damage"]
    damage_levels_building = ["none", "minor", "major", "destroyed"]
    features = []
    for idx in range(60):
        frame = flight_metadata[idx % len(flight_metadata)]
        uav = UAVPose(**frame["uav"])
        u_px = float(rng.uniform(220, 1700))
        v_px = float(rng.uniform(160, 920))
        bw = float(rng.uniform(32, 96))
        bh = float(rng.uniform(32, 84))
        lat, lon, _ = pixel_to_ground(u_px, v_px, uav, cam_model)

        obj_cls = classes[idx % len(classes)]
        if obj_cls == "building":
            # Higher damage in zones 2, 3, 4
            zid = zones[idx % len(zones)]["id"]
            if zid in ("zone-02", "zone-03", "zone-04"):
                dmg = str(
                    rng.choice(["minor", "major", "destroyed"], p=[0.2, 0.45, 0.35])
                )
            else:
                dmg = str(rng.choice(damage_levels_building, p=[0.4, 0.35, 0.2, 0.05]))
        elif obj_cls == "road_damage":
            dmg = str(rng.choice(["minor", "major"]))
        else:
            dmg = "not_applicable"

        # Assign zone_id by nearest zone center
        best_z = min(
            zones,
            key=lambda zn: (
                (zn["center_lat"] - lat) ** 2 + (zn["center_lon"] - lon) ** 2
            ),
        )

        features.append(
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [round(lon, 6), round(lat, 6)],
                },
                "properties": {
                    "id": f"det-{idx + 1:06d}",
                    "object_class": obj_cls,
                    "damage_level": dmg,
                    "confidence": round(float(rng.uniform(0.76, 0.98)), 2),
                    "bbox": [
                        round(u_px - bw / 2, 1),
                        round(v_px - bh / 2, 1),
                        round(bw, 1),
                        round(bh, 1),
                    ],
                    "frame_id": frame["frame_id"],
                    "timestamp": frame["timestamp"],
                    "source": "uav" if idx % 5 != 0 else "satellite",
                    "zone_id": best_z["id"],
                },
            }
        )

    detections = {"type": "FeatureCollection", "features": features}

    # Road network: 5x5 grid covering the 3 km x 3 km area
    lons = np.linspace(min_lon + 0.002, max_lon - 0.002, 5)
    lats = np.linspace(min_lat + 0.002, max_lat - 0.002, 5)
    road_features = []
    edge_id = 1
    for r in range(5):
        for c in range(5):
            if c < 4:
                p1 = [round(float(lons[c]), 6), round(float(lats[r]), 6)]
                p2 = [round(float(lons[c + 1]), 6), round(float(lats[r]), 6)]
                # Make some central/north-east roads flooded or blocked
                if r >= 2 and c >= 2 and (r + c) % 2 == 0:
                    status = "flooded"
                    speed = 12.0
                elif r == 3 and c == 1:
                    status = "blocked"
                    speed = 5.0
                else:
                    status = "open"
                    speed = 35.0
                road_features.append(
                    {
                        "type": "Feature",
                        "geometry": {"type": "LineString", "coordinates": [p1, p2]},
                        "properties": {
                            "id": f"road-{edge_id:03d}",
                            "length_m": 650.0,
                            "speed_kmh": speed,
                            "status": status,
                        },
                    }
                )
                edge_id += 1
            if r < 4:
                p1 = [round(float(lons[c]), 6), round(float(lats[r]), 6)]
                p2 = [round(float(lons[c]), 6), round(float(lats[r + 1]), 6)]
                if r >= 2 and c >= 3:
                    status = "flooded" if r == 2 else "damaged"
                    speed = 10.0
                else:
                    status = "open"
                    speed = 35.0
                road_features.append(
                    {
                        "type": "Feature",
                        "geometry": {"type": "LineString", "coordinates": [p1, p2]},
                        "properties": {
                            "id": f"road-{edge_id:03d}",
                            "length_m": 750.0,
                            "speed_kmh": speed,
                            "status": status,
                        },
                    }
                )
                edge_id += 1

    roads = {"type": "FeatureCollection", "features": road_features}

    facilities = [
        {
            "id": "fac-01",
            "name": "Metro General Hospital",
            "facility_type": "hospital",
            "lat": 12.981,
            "lon": 80.213,
            "zone_id": "zone-03",
        },
        {
            "id": "fac-02",
            "name": "Riverfront Relief Shelter",
            "facility_type": "shelter",
            "lat": 12.992,
            "lon": 80.226,
            "zone_id": "zone-02",
        },
        {
            "id": "fac-03",
            "name": "Central High School",
            "facility_type": "school",
            "lat": 12.982,
            "lon": 80.226,
            "zone_id": "zone-04",
        },
        {
            "id": "fac-04",
            "name": "South-West Community Clinic",
            "facility_type": "hospital",
            "lat": 12.973,
            "lon": 80.211,
            "zone_id": "zone-05",
        },
        {
            "id": "fac-05",
            "name": "Transit Hub Shelter",
            "facility_type": "shelter",
            "lat": 12.973,
            "lon": 80.228,
            "zone_id": "zone-06",
        },
    ]

    resources = [
        {
            "id": "base-west",
            "name": "West Command Depot",
            "lat": 12.972,
            "lon": 80.207,
            "units": {
                "rescue_boat": 3,
                "sar_team": 3,
                "ambulance": 4,
                "relief_truck": 4,
                "medical_team": 3,
            },
        },
        {
            "id": "base-south",
            "name": "South Staging Base",
            "lat": 12.972,
            "lon": 80.228,
            "units": {
                "rescue_boat": 2,
                "sar_team": 2,
                "ambulance": 3,
                "relief_truck": 3,
                "medical_team": 2,
            },
        },
        {
            "id": "base-north",
            "name": "North-West Fire Station",
            "lat": 12.998,
            "lon": 80.207,
            "units": {
                "rescue_boat": 2,
                "sar_team": 2,
                "ambulance": 2,
                "relief_truck": 2,
                "medical_team": 2,
            },
        },
    ]

    # Ground truth points for georeferencing accuracy evaluation (30 points)
    gt_points = []
    for i in range(30):
        frame = flight_metadata[i % len(flight_metadata)]
        uav = UAVPose(**frame["uav"])
        u_px = float(rng.uniform(350, 1570))
        v_px = float(rng.uniform(220, 860))
        t_lat, t_lon, _ = pixel_to_ground(u_px, v_px, uav, cam_model)
        gt_points.append(
            {
                "id": f"gt-{i + 1:03d}",
                "true_lat": round(t_lat, 7),
                "true_lon": round(t_lon, 7),
                "frame_id": frame["frame_id"],
            }
        )

    files = {
        "scenario.json": scenario,
        "detections.geojson": detections,
        "flight_metadata.json": flight_metadata,
        "roads.geojson": roads,
        "facilities.json": facilities,
        "resources.json": resources,
        "georef_ground_truth.json": gt_points,
    }
    for fname, payload in files.items():
        with (out_dir / fname).open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate TriageGrid scenario fixtures."
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(seed=args.seed)
    print(f"Generated fixtures in {DATA_DIR} with seed={args.seed}")
