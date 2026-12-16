"""Folium maps for the Campus Watch page."""
from __future__ import annotations

import folium

from core.config import (ASSEMBLY_POINTS, CAMERAS, CAMPUS_CENTRE, CAMPUS_ZOOM, COORDS_VERIFIED,
                         FIRE_RADIUS_M, SECURITY_POSTS)
from core.theme import COLORS

# Google Maps tiles are the most up to date for UMPSA Gambang (e.g. KK4 beside KK2).
# Note: these are Google's public tile URLs, fine for a class demo; a commercial
# app would need the official Google Maps Platform API instead.
GOOGLE_ROAD = "https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}"
GOOGLE_HYBRID = "https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}"


def _base_map(zoom: int) -> folium.Map:
    m = folium.Map(location=CAMPUS_CENTRE, zoom_start=zoom, tiles=None,
                   control_scale=True, max_zoom=20)
    folium.TileLayer(GOOGLE_ROAD, attr="Map data © Google", name="Google Maps",
                     max_zoom=20).add_to(m)
    folium.TileLayer(GOOGLE_HYBRID, attr="Imagery © Google", name="Google Satellite",
                     max_zoom=20).add_to(m)
    folium.TileLayer("OpenStreetMap", name="OpenStreetMap").add_to(m)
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
                      icon=folium.Icon(color="darkblue", icon="shield")).add_to(m)

    if not COORDS_VERIFIED:
        # Helper while setting up: click anywhere to see its lat/lon.
        folium.LatLngPopup().add_to(m)

    if alert_camera_id and status == "confirmed":
        cam = next(c for c in CAMERAS if c["id"] == alert_camera_id)
        folium.Circle(cam["pos"], radius=FIRE_RADIUS_M, color=COLORS["red"],
                      fill=True, fill_opacity=0.18, tooltip="Blocked fire area").add_to(m)
        if patrol:
            folium.PolyLine(patrol["coords"], color="#E65100", weight=6,
                            tooltip=f"Patrol route · {patrol['length_m']:.0f} m").add_to(m)
        if evac:
            folium.PolyLine(evac["coords"], color=COLORS["blue"], weight=6,
                            dash_array="10 8",
                            tooltip=f"Evacuation · {evac.get('assembly_point', '')} · "
                                    f"{evac['length_m']:.0f} m").add_to(m)
    folium.LayerControl(collapsed=True).add_to(m)
    return m
