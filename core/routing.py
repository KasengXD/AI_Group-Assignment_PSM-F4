"""
Shortest-route search on the campus walking network.

The graph file is made once by scripts/build_campus_graph.py (which uses
osmnx). The app itself only needs networkx, which keeps deployment light.
"""
from __future__ import annotations

import math
from pathlib import Path

import networkx as nx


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


def _edge_line(G: nx.Graph, u, v) -> list[tuple[float, float]]:
    """All points of the path between u and v, starting at u."""
    return [(G.nodes[u]["y"], G.nodes[u]["x"])] + _edge_points(G, u, v)


def _line_length(pts: list[tuple[float, float]]) -> float:
    return sum(haversine_m(*a, *b) for a, b in zip(pts, pts[1:]))


def _nearest_on_line(pts: list[tuple[float, float]], lat: float, lon: float):
    """Closest spot to (lat, lon) on a line: (metres away, piece index, (lat, lon))."""
    kx = 111_320 * math.cos(math.radians(lat))
    best = (float("inf"), 0, pts[0])
    for i, ((y1, x1), (y2, x2)) in enumerate(zip(pts, pts[1:])):
        ax, ay = (x1 - lon) * kx, (y1 - lat) * 111_320
        dx, dy = (x2 - x1) * kx, (y2 - y1) * 111_320
        size = dx * dx + dy * dy
        t = 0.0 if size == 0 else min(1.0, max(0.0, -(ax * dx + ay * dy) / size))
        gap = math.hypot(ax + t * dx, ay + t * dy)
        if gap < best[0]:
            best = (gap, i, (y1 + t * (y2 - y1), x1 + t * (x2 - x1)))
    return best


def nearest_path(G: nx.Graph, lat: float, lon: float):
    """The path closest to a point: (metres away, u, v, piece index, (lat, lon))."""
    best = None
    for u, v in G.edges:
        gap, i, spot = _nearest_on_line(_edge_line(G, u, v), lat, lon)
        if best is None or gap < best[0]:
            best = (gap, u, v, i, spot)
    return best


def snap_distance_m(G: nx.Graph, lat: float, lon: float) -> float:
    """How far a point is from the nearest path (to check coverage)."""
    return nearest_path(G, lat, lon)[0]


def add_place(G: nx.Graph, name, lat: float, lon: float):
    """Add a place to G and join it to the closest spot on the closest path.

    Joining to the closest *junction* instead can pick one on the other side
    of a road, which sends people across the road and back again.
    """
    _, u, v, i, spot = nearest_path(G, lat, lon)
    line = _edge_line(G, u, v)
    old = G[u][v]["length"]
    join = (name, "join")
    first, second = line[: i + 1] + [spot], [spot] + line[i + 1:]
    total = _line_length(line) or 1.0
    G.add_node(join, y=spot[0], x=spot[1])
    G.remove_edge(u, v)
    G.add_edge(u, join, length=old * _line_length(first) / total, geom=first, geom_from=u)
    G.add_edge(join, v, length=old * _line_length(second) / total, geom=second, geom_from=join)
    G.add_node(name, y=lat, x=lon)
    G.add_edge(name, join, length=haversine_m(lat, lon, *spot), geom=None, geom_from=name)
    return name


def _heuristic(G: nx.Graph):
    def h(u, v):
        return haversine_m(G.nodes[u]["y"], G.nodes[u]["x"], G.nodes[v]["y"], G.nodes[v]["x"])
    return h


def _metres_inside(pts: list[tuple[float, float]], lat: float, lon: float,
                   radius_m: float, step_m: float = 2.0) -> float:
    """How many metres of a line lie within radius_m of a point."""
    inside = 0.0
    for (y1, x1), (y2, x2) in zip(pts, pts[1:]):
        size = haversine_m(y1, x1, y2, x2)
        n = max(1, math.ceil(size / step_m))
        hits = sum(haversine_m(lat, lon, y1 + (y2 - y1) * (k + 0.5) / n,
                               x1 + (x2 - x1) * (k + 0.5) / n) < radius_m for k in range(n))
        inside += size * hits / n
    return inside


def avoid_area(G: nx.Graph, lat: float, lon: float, radius_m: float,
               penalty: float = 25.0) -> nx.Graph:
    """Copy of G where every metre walked inside the fire area costs `penalty`
    metres (edge attribute "cost").

    Paths are made very expensive rather than removed, so people who start
    inside the fire area can still leave by the shortest way out, but a route
    never goes back through the fire to save a few metres.
    """
    H = G.copy()
    for u, v, d in H.edges(data=True):
        inside = min(d["length"], _metres_inside(_edge_line(H, u, v), lat, lon, radius_m))
        d["cost"] = d["length"] + inside * (penalty - 1)
    return H


def _search(G: nx.Graph, s, t, method: str, weight: str) -> dict | None:
    try:
        if method == "astar":
            # straight-line distance never overestimates length or cost, so A* stays optimal
            path = nx.astar_path(G, s, t, heuristic=_heuristic(G), weight=weight)
        else:
            path = nx.dijkstra_path(G, s, t, weight=weight)
    except (nx.NetworkXNoPath, nx.NodeNotFound):
        return None
    return {"coords": path_coords(G, path), "length_m": nx.path_weight(G, path, weight="length"),
            "cost": nx.path_weight(G, path, weight=weight), "nodes_in_path": len(path),
            "path": path}


def shortest_route(G: nx.Graph, start: tuple[float, float], goal: tuple[float, float],
                   method: str = "dijkstra") -> dict | None:
    """Shortest walking route between two (lat, lon) points.

    Dijkstra's algorithm by default; "astar" gives the same distance and only
    looks at fewer junctions on the way. length_m is the full walk in metres,
    from point to point. Returns None if no route exists.
    """
    H = G.copy()
    add_place(H, "start", *start)
    add_place(H, "goal", *goal)
    return _search(H, "start", "goal", method, "length")


def evacuation_route(G: nx.Graph, fire: tuple[float, float], assembly_points: dict,
                     fire_radius_m: float, method: str = "dijkstra") -> dict | None:
    """Safest-shortest route from the fire to the best reachable assembly point:
    leave the fire area by the quickest way, then never pass through it again."""
    H = G.copy()
    add_place(H, "fire", *fire)
    for name, point in assembly_points.items():
        add_place(H, name, *point)
    H = avoid_area(H, fire[0], fire[1], fire_radius_m)
    routes = []
    for name in assembly_points:
        r = _search(H, "fire", name, method, "cost")
        if r:
            routes.append({**r, "assembly_point": name})
    return min(routes, key=lambda r: r["cost"], default=None)


def straight_line(start: tuple[float, float], goal: tuple[float, float]) -> dict:
    """Fallback when no graph file exists: a straight line, clearly labelled."""
    return {"coords": [start, goal], "length_m": haversine_m(*start, *goal),
            "nodes_in_path": 0, "straight_line": True}
