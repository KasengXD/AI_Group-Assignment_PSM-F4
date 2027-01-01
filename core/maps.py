"""Folium maps for the Campus Watch page."""
from __future__ import annotations

import folium
from branca.element import MacroElement
from folium.template import Template

from core.config import (ASSEMBLY_POINTS, CAMERAS, CAMPUS_CENTRE, CAMPUS_ZOOM, COORDS_VERIFIED,
                         FIRE_RADIUS_M, SECURITY_POSTS)
from core.theme import COLORS

# Google Maps tiles are the most up to date for UMPSA Gambang (e.g. KK4 beside KK2).
# Note: these are Google's public tile URLs, fine for a class demo; a commercial
# app would need the official Google Maps Platform API instead.
GOOGLE_ROAD = "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}"
GOOGLE_HYBRID = "https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}"

PATROL_COLOUR = "#E65100"   # orange


class Legend(MacroElement):
    """Box in the corner of the map that explains the markers and lines.

    Added as a Leaflet control because streamlit-folium only draws map
    elements, not extra HTML placed on the page around the map.
    """
    _template = Template("""
        {% macro script(this, kwargs) %}
            var {{ this.get_name() }} = L.control({position: "bottomright"});
            {{ this.get_name() }}.onAdd = function () {
                var div = L.DomUtil.create("div", "map-legend");
                div.style.cssText = "background:#FFFFFF;color:#0F1E3D;padding:8px 12px;" +
                    "border-radius:8px;box-shadow:0 1px 5px rgba(0,0,0,0.4);" +
                    "font:12px/1.7 sans-serif;";
                div.innerHTML = {{ this.html|tojson }};
                L.DomEvent.disableClickPropagation(div);
                return div;
            };
            {{ this.get_name() }}.addTo({{ this._parent.get_name() }});
        {% endmacro %}
    """)

    def __init__(self, status: str | None, has_paths: bool):
        super().__init__()
        self._name = "Legend"

        def dot(colour: str) -> str:
            return (f"width:12px;height:12px;border-radius:50%;background:{colour};"
                    "margin:0 7px;")

        def line(colour: str, style: str = "solid", width: int = 4) -> str:
            return f"width:26px;height:0;border-top:{width}px {style} {colour};"

        def pin(colour: str) -> str:
            return (f"width:12px;height:12px;border-radius:50% 50% 50% 0;background:{colour};"
                    "transform:rotate(-45deg);margin:0 7px;")

        rows = [(dot(COLORS["green"]), "Camera: normal")]
        if status in ("pending", "confirmed"):
            rows.append((dot(COLORS["red"]), "Camera: fire alert"))
        elif status == "false":
            rows.append((dot(COLORS["grey"]), "Camera: false alarm"))
        rows += [(pin("#38AADD"), "Assembly point (flag)"),
                 (pin("#00649F"), "Security post (shield)")]
        if has_paths:
            rows.append((line(COLORS["grey"], width=2), "Walking path"))
        if status == "confirmed":
            rows += [
                (line(PATROL_COLOUR), "Patrol route: security to the fire"),
                (line(COLORS["blue"], "dashed"), "Evacuation route: to the assembly point"),
                (f"width:12px;height:12px;box-sizing:border-box;border-radius:50%;"
                 f"border:2px solid {COLORS['red']};background:rgba(198,40,40,0.18);margin:0 7px;",
                 f"Fire area to avoid ({FIRE_RADIUS_M} m)"),
            ]
        # <details> lets the user click the title to fold the legend away
        self.html = ('<details open><summary style="cursor:pointer;font-weight:bold;">'
                     "Legend</summary>") + "".join(
            '<div style="display:flex;align-items:center;gap:8px;">'
            f'<span style="flex:none;{style}"></span>{label}</div>' for style, label in rows) + "</details>"


def _base_map(zoom: int) -> folium.Map:
    m = folium.Map(location=CAMPUS_CENTRE, zoom_start=zoom, tiles=None,
                   control_scale=True, max_zoom=20)
    # Only one base map may have show=True, otherwise they stack on each other.
    folium.TileLayer(GOOGLE_ROAD, attr="Map data © Google", name="Google Maps",
                     max_zoom=20, show=True).add_to(m)
    folium.TileLayer(GOOGLE_HYBRID, attr="Imagery © Google", name="Google Satellite",
                     max_zoom=20, show=False).add_to(m)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap", show=False).add_to(m)
    return m


def campus_map(alert_camera_id: str | None, status: str | None,
               patrol: dict | None, evac: dict | None,
               paths: list | None = None) -> folium.Map:
    m = _base_map(CAMPUS_ZOOM)

    if paths:
        # The campus walking network the routes are searched on
        layer = folium.FeatureGroup(name="Walking paths (OpenStreetMap)", show=True)
        folium.PolyLine(paths, color="#5B6475", weight=2, opacity=0.55,
                        tooltip="Walking path").add_to(layer)
        layer.add_to(m)

    for cam in CAMERAS:
        is_alert = cam["id"] == alert_camera_id and status in ("pending", "confirmed")
        colour = COLORS["red"] if is_alert else (
            COLORS["grey"] if cam["id"] == alert_camera_id and status == "false" else COLORS["green"])
        folium.CircleMarker(
            cam["pos"], radius=11 if is_alert else 8, color="#FFFFFF", weight=3,
            fill=True, fill_color=colour, fill_opacity=1,
            tooltip=f"{cam['id']} · {cam['name']}",
        ).add_to(m)

    for name, pos in ASSEMBLY_POINTS.items():
        folium.Marker(pos, tooltip=name,
                      icon=folium.Icon(color="blue", icon="flag")).add_to(m)

    for post in SECURITY_POSTS:
        folium.Marker(post["pos"], tooltip=post["name"],
                      icon=folium.Icon(color="darkblue", icon="shield", prefix="fa")).add_to(m)

    if not COORDS_VERIFIED:
        # Helper while setting up: click anywhere to see its lat/lon.
        folium.LatLngPopup().add_to(m)

    if alert_camera_id and status == "confirmed":
        cam = next(c for c in CAMERAS if c["id"] == alert_camera_id)
        folium.Circle(cam["pos"], radius=FIRE_RADIUS_M, color=COLORS["red"],
                      fill=True, fill_opacity=0.18, tooltip="Blocked fire area").add_to(m)
        if patrol:
            folium.PolyLine(patrol["coords"], color=PATROL_COLOUR, weight=6,
                            tooltip=f"Patrol route · {patrol['length_m']:.0f} m").add_to(m)
        if evac:
            folium.PolyLine(evac["coords"], color=COLORS["blue"], weight=6,
                            dash_array="10 8",
                            tooltip=f"Evacuation · {evac.get('assembly_point', '')} · "
                                    f"{evac['length_m']:.0f} m").add_to(m)
        # Zoom in so the fire and both routes fill the map
        lat, lon = cam["pos"]
        d = FIRE_RADIUS_M / 111_000  # radius in degrees, so the whole red circle fits
        points = [(lat - d, lon - d), (lat + d, lon + d)]
        points += [p for route in (patrol, evac) if route for p in route["coords"]]
        lats, lons = [p[0] for p in points], [p[1] for p in points]
        m.fit_bounds([(min(lats), min(lons)), (max(lats), max(lons))],
                     padding=(40, 40), max_zoom=18)
    Legend(status, has_paths=bool(paths)).add_to(m)
    folium.LayerControl(collapsed=True).add_to(m)
    return m
