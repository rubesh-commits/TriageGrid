"""Agent 1: Image Interpreter."""

from __future__ import annotations

import time
from collections import Counter

import numpy as np
from PIL import Image

from app.agents.base import AgentResult, AnalysisContext
from app.core.detector import FRAMES_DIR, Detector
from app.core.georeference import georeference_batch, haversine_m


def _zone_for_point(lat: float, lon: float, zones) -> str:
    """Return the zone containing a point, falling back to the nearest centre."""
    for zone in zones:
        min_lon, min_lat, max_lon, max_lat = zone.bbox
        if min_lon <= lon <= max_lon and min_lat <= lat <= max_lat:
            return zone.id
    nearest = min(
        zones, key=lambda z: haversine_m(lat, lon, z.center_lat, z.center_lon)
    )
    return nearest.id


class ImageInterpreterAgent:
    """Reads detections from UAV/satellite fixtures and attaches metadata."""

    name = "Image Interpreter"

    def run(self, context: AnalysisContext) -> AgentResult:
        t0 = time.perf_counter()
        features = context.data.detections.features
        by_source: Counter[str] = Counter()
        by_class: Counter[str] = Counter()
        records: list[dict] = []
        evidence_ids: list[str] = []

        for feat in features:
            props = feat.properties
            coords = feat.geometry.get("coordinates", [0.0, 0.0])
            by_source[props.source] += 1
            by_class[props.object_class] += 1
            evidence_ids.append(props.id)
            records.append(
                {
                    "id": props.id,
                    "object_class": props.object_class,
                    "damage_level": props.damage_level,
                    "confidence": props.confidence,
                    "lat": coords[1],
                    "lon": coords[0],
                    "frame_id": props.frame_id,
                    "timestamp": props.timestamp,
                    "source": props.source,
                    "zone_id": props.zone_id,
                }
            )

        context.georeferenced_detections = records
        live_count = 0
        live_by_class: Counter[str] = Counter()
        detector = context.detector or Detector()
        for frame in context.data.flight_metadata:
            img_path = FRAMES_DIR / f"{frame.frame_id}.jpg"
            if not img_path.is_file():
                continue
            with Image.open(img_path) as img:
                det_res = detector.detect_image(img.convert("RGB"))
            dets = det_res["detections"]
            if not dets:
                continue
            u_arr = np.array(
                [d["bbox"][0] + d["bbox"][2] / 2.0 for d in dets], dtype=float
            )
            v_arr = np.array(
                [d["bbox"][1] + d["bbox"][3] / 2.0 for d in dets], dtype=float
            )
            n = len(dets)
            lats, lons = georeference_batch(
                u_arr,
                v_arr,
                np.full(n, frame.uav.lat),
                np.full(n, frame.uav.lon),
                np.full(n, frame.uav.height_m),
                np.full(n, frame.uav.heading_deg),
                np.full(n, frame.uav.pitch_deg),
                frame.camera.fx,
                frame.camera.fy,
                frame.camera.cx,
                frame.camera.cy,
            )
            for idx, (d, lat, lon) in enumerate(zip(dets, lats, lons)):
                live_count += 1
                live_by_class[d["object_class"]] += 1
                det_id = f"live-{frame.frame_id}-{idx + 1}"
                records.append(
                    {
                        "id": det_id,
                        "object_class": d["object_class"],
                        "damage_level": "not_applicable",
                        "confidence": d["confidence"],
                        "lat": round(float(lat), 7),
                        "lon": round(float(lon), 7),
                        "frame_id": frame.frame_id,
                        "timestamp": frame.timestamp,
                        "source": "uav_live",
                        "method": d.get("method"),
                        "area_share": d.get("area_share"),
                        "zone_id": _zone_for_point(
                            float(lat), float(lon), context.data.scenario.zones
                        ),
                    }
                )

        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return AgentResult(
            agent=self.name,
            inputs_summary=f"{len(features)} precomputed fixtures + {live_count} live detector/CV detections across {len(context.data.flight_metadata)} UAV frames",
            outputs={
                "total_detections": len(records),
                "live_detections": live_count,
                "live_by_class": dict(live_by_class),
                "by_source": dict(by_source),
                "by_class": dict(by_class),
            },
            rationale=(
                f"Ingested {len(records)} georeferenced detections "
                f"({by_source.get('uav', 0)} UAV, {by_source.get('satellite', 0)} satellite) "
                f"spanning {context.data.scenario.before_timestamp} to {context.data.scenario.after_timestamp}."
            ),
            evidence_ids=evidence_ids,
            duration_ms=duration_ms,
        )
