"""Agent 3: Spatial Reasoner."""

from __future__ import annotations

import time

from app.agents.base import AgentResult, AnalysisContext
from app.core.georeference import haversine_m
from app.core.routing import compute_zone_accessibility


class SpatialReasonerAgent:
    """Evaluates road accessibility, nearby critical facilities, and isolated zones."""

    name = "Spatial Reasoner"

    def run(self, context: AnalysisContext) -> AgentResult:
        t0 = time.perf_counter()
        graph = context.data.road_graph
        bases = context.data.resources
        facilities = context.data.facilities

        zone_spatial: dict[str, dict] = {}
        isolated_zones: list[str] = []

        for z in context.data.scenario.zones:
            acc = compute_zone_accessibility(graph, z.bbox, bases)
            isolation = round(1.0 - acc, 4)
            if acc < 0.5:
                isolated_zones.append(z.id)

            nearby_facs = [
                f
                for f in facilities
                if f.zone_id == z.id
                or haversine_m(z.center_lat, z.center_lon, f.lat, f.lon) <= 500.0
            ]
            has_hospital = any(f.facility_type == "hospital" for f in nearby_facs)

            zone_spatial[z.id] = {
                "accessibility": acc,
                "isolation": isolation,
                "facility_count": len(nearby_facs),
                "has_hospital": has_hospital,
                "facility_names": [f.name for f in nearby_facs],
            }

        context.zone_spatial = zone_spatial
        duration_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        return AgentResult(
            agent=self.name,
            inputs_summary=(
                f"{graph.number_of_nodes()} road nodes, {graph.number_of_edges()} edges, "
                f"{len(facilities)} facilities, {len(bases)} bases"
            ),
            outputs={"zone_spatial": zone_spatial, "isolated_zones": isolated_zones},
            rationale=(
                f"Computed multi-modal road accessibility across {len(zone_spatial)} zones; "
                f"{len(isolated_zones)} zone(s) have <50% road node reachability."
            ),
            evidence_ids=[f.id for f in facilities],
            duration_ms=duration_ms,
        )
