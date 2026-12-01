"""Agent 4: Prioritiser."""

from __future__ import annotations

import time

from app.agents.base import AgentResult, AnalysisContext
from app.core.scoring import score_zones


class PrioritiserAgent:
    """Scores and ranks zones with explainable factor contributions."""

    name = "Prioritiser"

    def run(self, context: AnalysisContext) -> AgentResult:
        t0 = time.perf_counter()
        zone_inputs: list[dict] = []
        for z in context.data.scenario.zones:
            dmg = context.zone_damage.get(z.id, {})
            spt = context.zone_spatial.get(z.id, {})
            observed_flood = max(
                z.flooded_share, float(dmg.get("live_flood_coverage", 0.0))
            )
            zone_inputs.append(
                {
                    "zone_id": z.id,
                    "zone_name": z.name,
                    "damage": dmg.get("mean_damage", 0.0),
                    "raw_pop_exposure": z.population * observed_flood,
                    "raw_vulnerability": float(spt.get("facility_count", 0)),
                    "accessibility": spt.get("accessibility", 1.0),
                    "evidence_ids": dmg.get("evidence_ids", []),
                    "observed_flood_share": round(observed_flood, 4),
                }
            )

        ranked = score_zones(zone_inputs, weights=context.weights)
        inputs_by_id = {z["zone_id"]: z for z in zone_inputs}
        for item in ranked:
            f = item["factors"]
            observed_flood = inputs_by_id[item["zone_id"]]["observed_flood_share"]
            item["observed_flood_share"] = observed_flood
            item["why"] = (
                f"Damage={f['damage']:.2f}, PopExposure={f['population_exposure']:.2f}, "
                f"Vulnerability={f['vulnerability']:.2f}, Isolation={f['isolation']:.2f}, "
                f"ObservedFlood={observed_flood:.2f}"
            )

        context.ranked_zones = ranked
        top = ranked[0] if ranked else None
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return AgentResult(
            agent=self.name,
            inputs_summary=f"{len(zone_inputs)} zones scored with weights {context.weights}",
            outputs={"ranked_zones": ranked},
            rationale=(
                f"Ranked {len(ranked)} zones; highest priority is {top['zone_name']} "
                f"(score {top['priority_score']:.3f})."
                if top
                else "No zones to rank."
            ),
            evidence_ids=top["evidence_ids"] if top else [],
            duration_ms=duration_ms,
        )
