"""
Download the UMPSA Gambang walking paths from OpenStreetMap once and save them.

Run on your laptop (needs internet), from the project folder:
    python -m pip install osmnx
    python scripts/build_campus_graph.py

It covers every camera, security post and assembly point in core/config.py
automatically, then checks that each one is close to a path.

Writes:
    data/umpsa_walk.graphml   the walking paths (commit this to GitHub)
    data/umpsa_walk.png       a picture of the paths for your report
"""
import argparse
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import networkx as nx  # noqa: E402
import osmnx as ox  # noqa: E402

from core.config import CAMPUS_CENTRE, GRAPH_PATH, LOCATIONS  # noqa: E402
from core.routing import haversine_m, load_graph, snap_distance_m  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--margin", type=int, default=250,
                    help="extra metres around the furthest location")
    ap.add_argument("--exclude", nargs="*",
                    default=["motorway", "motorway_link", "trunk", "trunk_link"],
                    help="road types people should not be routed along (highways)")
    args = ap.parse_args()

    # Download far enough to include every location plus a margin
    furthest = max(haversine_m(*CAMPUS_CENTRE, *pos) for pos in LOCATIONS.values())
    dist = int(math.ceil(furthest + args.margin))
    print(f"Downloading walking paths within {dist} m of the campus centre...")
    G = ox.graph_from_point(CAMPUS_CENTRE, dist=dist, network_type="walk")
    print(f"Downloaded: {G.number_of_nodes()} junctions, {G.number_of_edges()} path pieces")

    # Never route people along highways
    drop = []
    for u, v, k, d in G.edges(keys=True, data=True):
        hw = d.get("highway")
        hw = hw if isinstance(hw, list) else [hw]
        if any(h in args.exclude for h in hw):
            drop.append((u, v, k))
    G.remove_edges_from(drop)
    print(f"Removed {len(drop)} highway pieces ({', '.join(args.exclude)})")

    # Keep only the largest connected part so every point can reach every other
    largest = max(nx.weakly_connected_components(G), key=len)
    G = G.subgraph(largest).copy()
    print(f"Kept largest connected part: {G.number_of_nodes()} junctions")

    GRAPH_PATH.parent.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(G, GRAPH_PATH)
    print(f"Saved {GRAPH_PATH}")

    ox.plot_graph(G, show=False, save=True, close=True, node_size=4,
                  filepath=str(GRAPH_PATH.with_suffix(".png")))
    print(f"Saved {GRAPH_PATH.with_suffix('.png')}")

    # Check every location is close to a path
    print("\nDistance from each location to the nearest path junction:")
    H = load_graph(GRAPH_PATH)
    far = []
    for name, pos in LOCATIONS.items():
        d = snap_distance_m(H, *pos)
        flag = "  <-- far from any path" if d > 60 else ""
        print(f"  {name:20s} {d:5.0f} m{flag}")
        if d > 60:
            far.append(name)
    if far:
        print("\nSome locations are far from the mapped paths. Routes there start/end at "
              "the nearest path. That is usually fine; if a route looks wrong, the path may "
              "be missing in OpenStreetMap.")
    else:
        print("\nAll locations are close to a path.")


if __name__ == "__main__":
    main()
