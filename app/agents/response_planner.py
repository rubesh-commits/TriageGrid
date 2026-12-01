"""Agent 5: Response Planner."""

from __future__ import annotations

import time

from app.agents.base import AgentResult, AnalysisContext
from app.core.allocation import allocate_resources


class ResponsePlannerAgent:
    """Assigns teams, vehicles, and supplies from nearest reachable bases."""

    name = "Response Planner"

    def run(self, context: AnalysisContext) -> AgentResult:
        t0 = time.perf_counter()
        zone_stats_by_id: dict[str, dict] = {}
        for z in context.data.scenario.zones:
            dmg = context.zone_damage.get(z.id, {})
            spt = context.zone_spatial.get(z.id, {})
            zone_stats_by_id[z.id] = {
                "center_lat": z.center_lat,
                "center_lon": z.center_lon,
                "population": z.population,
                "flooded_share": z.flooded_share,
                "damage": dmg.get("mean_damage", 0.0),
                "severe_buildings": dmg.get("severe_buildings", 0),
                "accessibility": spt.get("accessibility", 1.0),
                "isolation": spt.get("isolation", 0.0),
                "has_hospital": spt.get("has_hospital", False),
            }

        plan = allocate_resources(
            ranked_zones=context.ranked_zones,
            zone_stats_by_id=zone_stats_by_id,
            bases=context.data.resources,
            road_graph=context.data.road_graph,
        )
        context.deployment_plan = plan
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return AgentResult(
            agent=self.name,
            inputs_summary=f"{len(context.ranked_zones)} ranked zones, {len(context.data.resources)} bases",
            outputs=plan,
            rationale=(
                f"Generated {len(plan['assignments'])} resource assignments "
                f"and identified {len(plan['unmet_needs'])} unmet need(s)."
            ),
            evidence_ids=[z["zone_id"] for z in context.ranked_zones],
            duration_ms=duration_ms,
        )
