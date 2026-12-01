"""Road network graph construction, vehicle-mode filtering, and Dijkstra routing."""

from __future__ import annotations

import networkx as nx

from app.core.georeference import haversine_m
from app.schemas import ResourceBase, RouteResponse, VehicleType

PASSABLE_STATUSES: dict[VehicleType, set[str]] = {
    "truck": {"open"},
    "ambulance": {"open"},
    "rescue_boat": {"open", "flooded"},
}


def build_road_graph(roads_geojson: dict) -> nx.Graph:
    """Build an undirected weighted NetworkX graph from a GeoJSON FeatureCollection."""
    g = nx.Graph()
    for feature in roads_geojson.get("features", []):
        geom = feature.get("geometry", {})
        props = feature.get("properties", {})
        if geom.get("type") != "LineString":
            continue
        coords = geom.get("coordinates", [])
        if len(coords) < 2:
            continue
        u = (round(float(coords[0][0]), 6), round(float(coords[0][1]), 6))
        v = (round(float(coords[-1][0]), 6), round(float(coords[-1][1]), 6))
        length_m = float(props.get("length_m", haversine_m(u[1], u[0], v[1], v[0])))
        speed_kmh = max(1.0, float(props.get("speed_kmh", 30.0)))
        status = str(props.get("status", "open"))
        travel_time_min = (length_m / 1000.0) / speed_kmh * 60.0

        g.add_node(u, lon=u[0], lat=u[1])
        g.add_node(v, lon=v[0], lat=v[1])
        g.add_edge(
            u,
            v,
            id=props.get("id", ""),
            length_m=length_m,
            speed_kmh=speed_kmh,
            status=status,
            travel_time_min=travel_time_min,
            coordinates=coords,
        )
    return g


def filter_graph_for_vehicle(graph: nx.Graph, vehicle_type: VehicleType) -> nx.Graph:
    """Return a subgraph containing only edges passable by the given vehicle type."""
    allowed = PASSABLE_STATUSES[vehicle_type]
    filtered = nx.Graph()
    filtered.add_nodes_from(graph.nodes(data=True))
    for u, v, data in graph.edges(data=True):
        if data.get("status") in allowed:
            filtered.add_edge(u, v, **data)
    return filtered


def find_nearest_node(
    graph: nx.Graph, lat: float, lon: float
) -> tuple[float, float] | None:
    """Find the closest graph node to (lat, lon) by haversine distance."""
    best_node = None
    best_dist = float("inf")
    for node, data in graph.nodes(data=True):
        d = haversine_m(lat, lon, data["lat"], data["lon"])
        if d < best_dist:
            best_dist = d
            best_node = node
    return best_node


def shortest_route(
    graph: nx.Graph,
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    vehicle_type: VehicleType = "truck",
) -> RouteResponse:
    """Compute shortest-time route between origin and destination for a vehicle type."""
    fg = filter_graph_for_vehicle(graph, vehicle_type)
    orig_node = find_nearest_node(fg, origin_lat, origin_lon)
    dest_node = find_nearest_node(fg, dest_lat, dest_lon)

    if orig_node is None or dest_node is None:
        return RouteResponse(
            reachable=False,
            vehicle_type=vehicle_type,
            reason="No road network nodes available.",
        )

    try:
        path = nx.shortest_path(fg, orig_node, dest_node, weight="travel_time_min")
    except nx.NetworkXNoPath:
        return RouteResponse(
            reachable=False,
            vehicle_type=vehicle_type,
            reason=f"No passable route for {vehicle_type} due to blocked or damaged roads.",
        )

    total_dist = 0.0
    total_time = 0.0
    coords: list[list[float]] = []
    for i in range(len(path) - 1):
        edge = fg[path[i]][path[i + 1]]
        total_dist += float(edge["length_m"])
        total_time += float(edge["travel_time_min"])
        coords.append([path[i][0], path[i][1]])
    coords.append([path[-1][0], path[-1][1]])

    return RouteResponse(
        reachable=True,
        vehicle_type=vehicle_type,
        distance_m=round(total_dist, 1),
        travel_time_min=round(total_time, 2),
        coordinates=coords,
    )


def compute_zone_accessibility(
    graph: nx.Graph,
    zone_bbox: list[float],
    bases: list[ResourceBase],
) -> float:
    """Compute share of road nodes in zone_bbox reachable from at least one base by any vehicle."""
    min_lon, min_lat, max_lon, max_lat = zone_bbox
    zone_nodes = [
        n
        for n, d in graph.nodes(data=True)
        if min_lon <= d["lon"] <= max_lon and min_lat <= d["lat"] <= max_lat
    ]
    if not zone_nodes:
        return 0.0

    reachable_nodes: set[tuple[float, float]] = set()
    for vtype in ("truck", "ambulance", "rescue_boat"):
        fg = filter_graph_for_vehicle(graph, vtype)
        for base in bases:
            bnode = find_nearest_node(fg, base.lat, base.lon)
            if bnode is not None and bnode in fg:
                reachable_nodes.update(nx.node_connected_component(fg, bnode))

    hit = sum(1 for n in zone_nodes if n in reachable_nodes)
    return round(hit / len(zone_nodes), 4)
