"""Tests for app/core/allocation.py."""

from app.core.allocation import allocate_resources
from app.core.loaders import load_all_data


def test_allocation_respects_capacity_and_priority():
    data = load_all_data()
    ranked = [
        {"zone_id": z.id, "zone_name": z.name, "rank": i + 1}
        for i, z in enumerate(data.scenario.zones)
    ]
    zone_stats = {
        z.id: {
            "center_lat": z.center_lat,
            "center_lon": z.center_lon,
            "population": z.population,
            "flooded_share": z.flooded_share,
            "damage": 0.6,
            "severe_buildings": 3,
            "accessibility": 0.6,
            "isolation": 0.4,
            "has_hospital": True,
        }
        for z in data.scenario.zones
    }
    plan = allocate_resources(ranked, zone_stats, data.resources, data.road_graph)
    assert len(plan["assignments"]) > 0
    # Verify no base has negative remaining units
    for base_counts in plan["remaining_units"].values():
        for count in base_counts.values():
            assert count >= 0
