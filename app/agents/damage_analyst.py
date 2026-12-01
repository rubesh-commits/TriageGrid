"""Agent 2: Damage Analyst."""

from __future__ import annotations

import time
from collections import Counter

from app.agents.base import AgentResult, AnalysisContext
from app.core.scoring import DAMAGE_WEIGHTS


class DamageAnalystAgent:
    """Grades building and road damage and aggregates statistics per zone."""

    name = "Damage Analyst"

    def run(self, context: AnalysisContext) -> AgentResult:
        t0 = time.perf_counter()
        zone_damage: dict[str, dict] = {}
        all_evidence: list[str] = []

        for z in context.data.scenario.zones:
            z_dets = [d for d in context.georeferenced_detections if d["zone_id"] == z.id]
            bldg_dets = [d for d in z_dets if d["object_class"] == "building"]
            road_dmg_dets = [d for d in z_dets if d["object_class"] == "road_damage"]

            counts: Counter[str] = Counter(d["damage_level"] for d in bldg_dets)
            if bldg_dets:
                mean_dmg = sum(DAMAGE_WEIGHTS.get(d["damage_level"], 0.0) for d in bldg_dets) / len(bldg_dets)
            else:
                mean_dmg = 0.0

            severe_buildings = counts.get("major", 0) + counts.get("destroyed", 0)
            ev_ids = [d["id"] for d in bldg_dets + road_dmg_dets]
            all_evidence.extend(ev_ids)

            zone_damage[z.id] = {
                "mean_damage": round(mean_dmg, 4),
                "building_count": len(bldg_dets),
                "severe_buildings": severe_buildings,
                "road_damage_count": len(road_dmg_dets),
                "counts_by_level": dict(counts),
                "evidence_ids": ev_ids,
            }

        context.zone_damage = zone_damage
        total_severe = sum(v["severe_buildings"] for v in zone_damage.values())
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return AgentResult(
            agent=self.name,
            inputs_summary=f"{len(context.georeferenced_detections)} detections across {len(zone_damage)} zones",
            outputs={"zone_damage": zone_damage, "total_severe_buildings": total_severe},
            rationale=(
                f"Assessed building and road damage across {len(zone_damage)} zones; "
                f"identified {total_severe} major or destroyed buildings."
            ),
            evidence_ids=all_evidence,
            duration_ms=duration_ms,
        )
