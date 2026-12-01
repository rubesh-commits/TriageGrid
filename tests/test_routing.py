"""Tests for app/core/routing.py."""

from app.core.routing import build_road_graph, shortest_route


def _sample_roads() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[80.20, 12.98], [80.21, 12.98]],
                },
                "properties": {
                    "id": "r1",
                    "length_m": 1000.0,
                    "speed_kmh": 30.0,
                    "status": "open",
                },
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[80.21, 12.98], [80.22, 12.98]],
                },
                "properties": {
                    "id": "r2",
                    "length_m": 1000.0,
                    "speed_kmh": 15.0,
                    "status": "flooded",
                },
            },
            {
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[80.22, 12.98], [80.23, 12.98]],
                },
                "properties": {
                    "id": "r3",
                    "length_m": 1000.0,
                    "speed_kmh": 10.0,
                    "status": "blocked",
                },
            },
        ],
    }


def test_truck_blocked_by_flooded_and_blocked():
    g = build_road_graph(_sample_roads())
    res_open = shortest_route(g, 12.98, 80.20, 12.98, 80.21, vehicle_type="truck")
    assert res_open.reachable is True
    assert res_open.distance_m == 1000.0

    res_flooded = shortest_route(g, 12.98, 80.20, 12.98, 80.22, vehicle_type="truck")
    assert res_flooded.reachable is False


def test_rescue_boat_uses_flooded_not_blocked():
    g = build_road_graph(_sample_roads())
    res_boat = shortest_route(g, 12.98, 80.20, 12.98, 80.22, vehicle_type="rescue_boat")
    assert res_boat.reachable is True
    assert res_boat.distance_m == 2000.0

    res_blocked = shortest_route(
        g, 12.98, 80.20, 12.98, 80.23, vehicle_type="rescue_boat"
    )
    assert res_blocked.reachable is False
