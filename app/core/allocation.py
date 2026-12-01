"""Rule-based resource allocation and route assignment."""

from __future__ import annotations

import networkx as nx

from app.core.routing import shortest_route
from app.schemas import ResourceBase, VehicleType

UNIT_TO_VEHICLE: dict[str, VehicleType] = {
    "rescue_boat": "rescue_boat",
    "sar_team": "truck",
    "ambulance": "ambulance",
    "relief_truck": "truck",
    "medical_team": "ambulance",
}


def derive_zone_needs(zone_stat: dict) -> list[tuple[str, str]]:
    """Derive (unit_type, reason) pairs for a zone based on its damage and access."""
    needs: list[tuple[str, str]] = []
    if (
        zone_stat.get("flooded_share", 0.0) >= 0.3
        and zone_stat.get("isolation", 0.0) >= 0.25
    ):
        needs.append(("rescue_boat", "High flood extent with partial road isolation"))
    if zone_stat.get("severe_buildings", 0) >= 2:
        needs.append(("sar_team", "Multiple major/destroyed buildings detected"))
    if (
        zone_stat.get("has_hospital", False)
        and zone_stat.get("accessibility", 0.0) > 0.0
    ):
        needs.append(
            ("ambulance", "Hospital in zone requires patient-transfer capacity")
        )
    if zone_stat.get("population", 0) >= 1000 and zone_stat.get("damage", 0.0) >= 0.2:
        needs.append(
            ("relief_truck", "Large exposed population requires relief supplies")
        )
        needs.append(("medical_team", "Exposed population with building damage"))
    return needs


def allocate_resources(
    ranked_zones: list[dict],
    zone_stats_by_id: dict[str, dict],
    bases: list[ResourceBase],
    road_graph: nx.Graph,
) -> dict:
    """Allocate available units from nearest reachable bases in priority order."""
    # Deep copy available unit counts so we never mutate input
    remaining: dict[str, dict[str, int]] = {b.id: dict(b.units) for b in bases}
    base_by_id: dict[str, ResourceBase] = {b.id: b for b in bases}

    assignments: list[dict] = []
    unmet_needs: list[dict] = []

    for zone in ranked_zones:
        zid = zone["zone_id"]
        zstat = zone_stats_by_id[zid]
        needs = derive_zone_needs(zstat)

        for unit_type, reason in needs:
            vehicle = UNIT_TO_VEHICLE.get(unit_type, "truck")
            best_base: ResourceBase | None = None
            best_route = None

            for base in bases:
                if remaining[base.id].get(unit_type, 0) <= 0:
                    continue
                route = shortest_route(
                    road_graph,
                    base.lat,
                    base.lon,
                    zstat["center_lat"],
                    zstat["center_lon"],
                    vehicle_type=vehicle,
                )
                if not route.reachable:
                    continue
                if best_route is None or (
                    route.travel_time_min is not None
                    and best_route.travel_time_min is not None
                    and route.travel_time_min < best_route.travel_time_min
                ):
                    best_base = base
                    best_route = route

            if best_base is not None and best_route is not None:
                remaining[best_base.id][unit_type] -= 1
                assignments.append(
                    {
                        "zone_id": zid,
                        "zone_name": zone["zone_name"],
                        "priority_rank": zone["rank"],
                        "unit_type": unit_type,
                        "vehicle_type": vehicle,
                        "base_id": best_base.id,
                        "base_name": best_base.name,
                        "travel_time_min": best_route.travel_time_min,
                        "distance_m": best_route.distance_m,
                        "route_coordinates": best_route.coordinates,
                        "reason": reason,
                    }
                )
            else:
                unmet_needs.append(
                    {
                        "zone_id": zid,
                        "zone_name": zone["zone_name"],
                        "unit_type": unit_type,
                        "reason": f"{reason} (no available unit with passable {vehicle} route)",
                    }
                )

    return {
        "assignments": assignments,
        "unmet_needs": unmet_needs,
        "remaining_units": {
            base_by_id[bid].name: counts for bid, counts in remaining.items()
        },
    }
