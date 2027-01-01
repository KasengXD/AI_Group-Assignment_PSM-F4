"""Section 2: the campus map with the patrol and evacuation routes."""
import html

import streamlit as st

from app_pages.watch import get_graph
from core import config as C
from core.maps import PATROL_COLOUR, campus_map
from core.nav import next_link
from core.routing import walking_paths
from core.theme import COLORS, words


@st.cache_resource(show_spinner=False)
def get_paths():
    G = get_graph()
    return walking_paths(G) if G is not None else None


@st.cache_data(show_spinner=False, max_entries=20)
def map_html(camera_id, status, patrol, evac) -> str:
    # Cached so that the map keeps its zoom when something else on the page changes
    return campus_map(camera_id, status, patrol, evac, paths=get_paths()).get_root().render()


def minutes(route: dict) -> int:
    return max(1, round(route["length_m"] / C.WALK_M_PER_MIN))


def for_map(route: dict | None) -> dict | None:
    """Only what the map draws, so that the cache key stays small."""
    return route and {k: route[k] for k in ("coords", "length_m", "assembly_point") if k in route}


def legend() -> str:
    def dot(colour, kind=""):
        return f'<i class="{kind}" style="background:{colour}"></i>'

    def line(colour, style):
        return f'<i class="line" style="border-top:4px {style} {colour}"></i>'

    items = [(dot(COLORS["map_green"]), "Camera, normal"), (dot(COLORS["map_red"]), "Camera, fire"),
             (dot("#38AADD", "pin"), "Assembly point"), (dot("#00649F", "pin"), "Security post"),
             (line(PATROL_COLOUR, "solid"), "Patrol route"), (line(COLORS["blue"], "dashed"), "Evacuation")]
    return '<div class="sw-legend">' + "".join(f"<span>{i}{t}</span>" for i, t in items) + "</div>"


def render() -> None:
    inc = st.session_state.incident
    status = inc["status"] if inc else None
    left, right = st.columns([1, 2.05], gap=None)

    with left, st.container(key="text_map"):
        if status == "confirmed":
            p, e = inc["patrol"], inc["evac"]
            words("<h2>Two routes to the scene and to safety</h2>"
                  "<p>Security walks the orange route. Residents leave by the blue one.</p>")
            words(f"""<div class="pair">
                <div><p style="font-weight:600;color:#B23C00">Patrol</p>
                  <p class="big" style="color:inherit">{minutes(p)} min</p>
                  <p class="small">{p['length_m']:.0f} m on foot from {html.escape(inc['patrol_from'])}</p></div>
                <div><p class="label">Evacuation</p>
                  <p class="big" style="color:inherit">{minutes(e)} min</p>
                  <p class="small">{e['length_m']:.0f} m to {html.escape(e['assembly_point'])}</p></div></div>""")
        elif status == "pending":
            words(f"<h2>{inc['camera_id']} needs a decision</h2>"
                  "<p>Confirm the fire in the Watch section to draw the routes.</p>")
        else:
            words(f"<h2>Every camera on one map</h2><p>{len(C.CAMERAS)} cameras, {len(C.ASSEMBLY_POINTS)} "
                  f"assembly points and {len(C.SECURITY_POSTS)} security posts. Routes appear here once a "
                  "fire is confirmed.</p>")
        st.html(legend())
        if get_graph() is None:
            st.info("Walking paths not added yet, so routes are straight lines. Run "
                    "`python scripts/build_campus_graph.py` once to add data/umpsa_walk.graphml.")
        else:
            words('<p class="small">Shortest routes use Dijkstra\'s algorithm on OpenStreetMap walking paths '
                  f"and avoid the {C.FIRE_RADIUS_M} m around the fire where possible. They are indicative "
                  "only. Hold Ctrl while scrolling to zoom the map.</p>")
        next_link("respond", "Scroll for who to call")

    with right, st.container(key="map_box"):
        st.iframe(map_html(inc["camera_id"] if inc else None, status,
                           for_map(inc["patrol"]) if inc else None, for_map(inc["evac"]) if inc else None),
                  height=650, alt="Campus map")
