"""Folium map for the Map section."""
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


class MapControls(MacroElement):
    """Lets the page scroll over the map, and adds a button back to the first view.

    Scrolling moves the page to the next section, so the mouse wheel zooms the
    map only while Ctrl (or Cmd) is held.
    """
    _template = Template("""
        {% macro script(this, kwargs) %}
            (function (map) {
                var last = 0;
                map.getContainer().addEventListener("wheel", function (e) {
                    if (!e.ctrlKey && !e.metaKey) return;
                    e.preventDefault();
                    if (Date.now() - last < 200) return;
                    last = Date.now();
                    map.setZoomAround(map.mouseEventToContainerPoint(e), map.getZoom() + (e.deltaY < 0 ? 1 : -1));
                }, {passive: false});
                map.whenReady(function () {
                    var centre = map.getCenter(), zoom = map.getZoom();
                    var home = L.control({position: "topleft"});
                    home.onAdd = function () {
                        var box = L.DomUtil.create("div", "leaflet-bar");
                        box.innerHTML = '<a href="#" role="button" title="Back to the first view" ' +
                            'aria-label="Back to the first view" style="font-size:20px">&#8982;</a>';
                        L.DomEvent.disableClickPropagation(box);
                        box.firstChild.onclick = function (e) { e.preventDefault(); map.setView(centre, zoom); };
                        return box;
                    };
                    home.addTo(map);
                });
            })({{ this._parent.get_name() }});
        {% endmacro %}
    """)


def _base_map(zoom: int) -> folium.Map:
    m = folium.Map(location=CAMPUS_CENTRE, zoom_start=zoom, tiles=None,
                   control_scale=True, max_zoom=20, scrollWheelZoom=False)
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
        colour = COLORS["map_red"] if is_alert else (
            COLORS["map_grey"] if cam["id"] == alert_camera_id and status == "false" else COLORS["map_green"])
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
        folium.Circle(cam["pos"], radius=FIRE_RADIUS_M, color=COLORS["map_red"],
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
    folium.LayerControl(collapsed=True).add_to(m)
    MapControls().add_to(m)
    return m
