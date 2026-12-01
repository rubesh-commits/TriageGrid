"""Agent 1: Image Interpreter."""

from __future__ import annotations

import time
from collections import Counter

from app.agents.base import AgentResult, AnalysisContext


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
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return AgentResult(
            agent=self.name,
            inputs_summary=f"{len(features)} detection features across {len(context.data.flight_metadata)} UAV frames",
            outputs={
                "total_detections": len(records),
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
