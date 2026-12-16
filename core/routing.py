"""
Shortest-route search on the campus walking network.

The graph file is made once by scripts/build_campus_graph.py (which uses
osmnx). The app itself only needs networkx, which keeps deployment light.
"""
from __future__ import annotations

import math
from pathlib import Path

import networkx as nx
import numpy as np


def haversine_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _parse_linestring(wkt: str) -> list[tuple[float, float]]:
    """'LINESTRING (lon lat, lon lat, ...)' -> [(lat, lon), ...]"""
    inner = wkt[wkt.index("(") + 1: wkt.rindex(")")]
    pts = []
    for pair in inner.split(","):
        lon, lat = pair.split()[:2]
        pts.append((float(lat), float(lon)))
    return pts


def load_graph(path: str | Path) -> nx.Graph:
    """Load the osmnx GraphML file as a simple undirected graph.

    Node attributes y (lat) and x (lon) and edge attribute length (metres)
    are converted to floats. Parallel edges keep the shortest length.
    Curved paths keep their real shape (osmnx "geometry"), so routes are drawn
    along the path instead of cutting corners.
    """
    raw = nx.read_graphml(str(path))
    G = nx.Graph()
    for n, d in raw.nodes(data=True):
        G.add_node(n, y=float(d["y"]), x=float(d["x"]))
    for u, v, d in raw.edges(data=True):
        length = float(d.get("length", 0) or 0)
        if length <= 0:
            length = haversine_m(G.nodes[u]["y"], G.nodes[u]["x"],
                                 G.nodes[v]["y"], G.nodes[v]["x"])
        geom = None
        if d.get("geometry"):
            try:
                geom = _parse_linestring(d["geometry"])
            except (ValueError, IndexError):
                geom = None
        if not G.has_edge(u, v) or length < G[u][v]["length"]:
            G.add_edge(u, v, length=length, geom=geom, geom_from=u)
    return G


def _edge_points(G: nx.Graph, a, b) -> list[tuple[float, float]]:
    """Points along the path from node a to node b (excluding a)."""
    d = G[a][b]
    geom = d.get("geom")
    if not geom:
        return [(G.nodes[b]["y"], G.nodes[b]["x"])]
    pts = geom if d.get("geom_from") == a else list(reversed(geom))
    return pts[1:]


def path_coords(G: nx.Graph, path: list) -> list[tuple[float, float]]:
    coords = [(G.nodes[path[0]]["y"], G.nodes[path[0]]["x"])]
    for a, b in zip(path, path[1:]):
        coords += _edge_points(G, a, b)
    return coords


def walking_paths(G: nx.Graph) -> list[list[tuple[float, float]]]:
    """Every path in the network as a list of lines, for drawing on the map."""
    lines = []
    for u, v, d in G.edges(data=True):
        lines.append(d.get("geom") or [(G.nodes[u]["y"], G.nodes[u]["x"]),
                                       (G.nodes[v]["y"], G.nodes[v]["x"])])
    return lines


def snap_distance_m(G: nx.Graph, lat: float, lon: float) -> float:
    """How far a point is from the nearest path junction (to check coverage)."""
    n = nearest_node(G, lat, lon)
    return haversine_m(lat, lon, G.nodes[n]["y"], G.nodes[n]["x"])


def nearest_node(G: nx.Graph, lat: float, lon: float):
    nodes = list(G.nodes)
    ys = np.array([G.nodes[n]["y"] for n in nodes])
    xs = np.array([G.nodes[n]["x"] for n in nodes])
    # equirectangular approximation is plenty for a campus-sized area
    dy = (ys - lat) * 111_320
    dx = (xs - lon) * 111_320 * math.cos(math.radians(lat))
    return nodes[int(np.argmin(dx * dx + dy * dy))]


def _heuristic(G: nx.Graph):
    def h(u, v):
        return haversine_m(G.nodes[u]["y"], G.nodes[u]["x"], G.nodes[v]["y"], G.nodes[v]["x"])
    return h


def avoid_area(G: nx.Graph, lat: float, lon: float, radius_m: float,
               penalty: float = 25.0) -> tuple[nx.Graph, int]:
    """Copy of G where every path touching the fire area costs `penalty` times
    its length (edge attribute "cost").

    Paths are made very expensive rather than removed, so people who start
    inside the fire area can still leave by the shortest way out, but a route
    never goes back through the fire to save a few metres.
    """
    H = G.copy()
    inside = {n for n, d in H.nodes(data=True)
              if haversine_m(lat, lon, d["y"], d["x"]) < radius_m}
    for u, v, d in H.edges(data=True):
        d["cost"] = d["length"] * (penalty if (u in inside or v in inside) else 1.0)
    return H, len(inside)


def shortest_route(G: nx.Graph, start: tuple[float, float], goal: tuple[float, float],
                   method: str = "astar", weight: str = "length") -> dict | None:
    """A* (default) or Dijkstra between two (lat, lon) points.

    `weight` is what the search minimises ("length", or "cost" after
    avoid_area). The returned length_m is always the real distance in metres.
    Returns {"coords", "length_m", "nodes_in_path"} or None if no path exists.
    """
    s = nearest_node(G, *start)
    t = nearest_node(G, *goal)
    try:
        if method == "dijkstra":
            path = nx.dijkstra_path(G, s, t, weight=weight)
        else:
            # straight-line distance never overestimates length or cost, so A* stays optimal
            path = nx.astar_path(G, s, t, heuristic=_heuristic(G), weight=weight)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None
    length = nx.path_weight(G, path, weight="length")
    coords = [start] + path_coords(G, path) + [goal]
    return {"coords": coords, "length_m": length, "nodes_in_path": len(path), "path": path}


def evacuation_route(G: nx.Graph, fire: tuple[float, float], assembly_points: dict,
                     fire_radius_m: float) -> dict | None:
    """Safest-shortest route from the fire to the best reachable assembly point:
    leave the fire area by the quickest way, then never pass through it again."""
    H, n_inside = avoid_area(G, fire[0], fire[1], fire_radius_m)
    best, best_cost = None, float("inf")
    for name, point in assembly_points.items():
        r = shortest_route(H, fire, point, weight="cost")
        if r is None:
            continue
        cost = nx.path_weight(H, r["path"], weight="cost")
        if cost < best_cost:
            best, best_cost = {**r, "assembly_point": name}, cost
    if best:
        best["nodes_in_fire_area"] = n_inside
    return best


def straight_line(start: tuple[float, float], goal: tuple[float, float]) -> dict:
    """Fallback when no graph file exists: a straight line, clearly labelled."""
    return {"coords": [start, goal], "length_m": haversine_m(*start, *goal),
            "nodes_in_path": 0, "straight_line": True}
