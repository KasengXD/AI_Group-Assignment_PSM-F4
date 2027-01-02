"""
All the settings your group will edit live in this one file.

Search for "TODO" to find the values you still need to fill in.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# File locations
# ---------------------------------------------------------------------------
MODEL_PATH = ROOT / "models" / "best.pt"            # your trained YOLO weights
DEMO_VIDEO_DIR = ROOT / "demo_videos"                # short D-Fire clips (10–20 s)
DEMO_IMAGE_DIR = ROOT / "demo_images"                # D-Fire test images + UMPSA trial photos
GRAPH_PATH = ROOT / "data" / "umpsa_walk.graphml"    # made by scripts/build_campus_graph.py
RESULTS_DIR = ROOT / "results"                       # made by scripts/train_colab.py
LOGO_PATH = ROOT / "assets" / "umpsa_logo.png"       # official UMPSA logo (add it yourself)

# ---------------------------------------------------------------------------
# Detection settings (defaults; the sidebar lets you change them)
# ---------------------------------------------------------------------------
IMG_SIZE = 640
CONF_THRESHOLD = 0.50      # a frame "counts" if fire or smoke is at least this confident
ALERT_FRAMES = 5           # ...for this many processed frames in a row
FRAME_STRIDE = 4           # process every 4th frame to keep the app fast on CPU
DISPLAY_CONF = 0.25        # boxes below this are not drawn at all
# Lowest and highest values of the Alert settings sliders. 0.70 is the strictest
# threshold at which the CAM-05 fire video still raises an alert with the other
# two sliders at any value, their maximum included.
THRESHOLD_LIMITS = (0.30, 0.70)
ALERT_FRAMES_LIMITS = (1, 15)
FRAME_STRIDE_LIMITS = (1, 10)

# ---------------------------------------------------------------------------
# Campus geography
# ---------------------------------------------------------------------------
CAMPUS_NAME = "UMPSA Gambang campus"

# TODO: set to True once every coordinate below has been checked on a real map.
# While False, the app shows a note that camera positions are placeholders.
COORDS_VERIFIED = True

# Centre of the map: middle of the Gambang campus, from the library (south-west)
# to Kolej Kediaman 4 (north-east).
CAMPUS_CENTRE = (3.7263, 103.1232)
CAMPUS_ZOOM = 16


def _near(dlat_m: float, dlon_m: float) -> tuple[float, float]:
    """Placeholder position: metres north/east of CAMPUS_CENTRE.
    Replace every _near(...) below with real (lat, lon) values."""
    lat, lon = CAMPUS_CENTRE
    return (lat + dlat_m / 111_320, lon + dlon_m / 111_000)


# Known points, from Waze / Google place listings (Dec 2026).
_KK1 = (3.7244263, 103.1248034)       # Kolej Kediaman 1 UMPSA
_KK2 = (3.7291138, 103.1241185)       # Kolej Kediaman 2 UMPSA
_KK3 = (3.7232067, 103.1254389)       # Kolej Kediaman 3, UMP
_KK4 = (3.7324449, 103.1258140)       # Kolej Kediaman 4, UMP
_KAFE = (3.7237828, 103.1248882)      # Kafeteria UMP Kampus Gambang (Kafe Pelajar)
_LIBRARY = (3.721949, 103.120871)     # UMPSA Library (Gambang)
_MINI_STADIUM = (3.7202252, 103.1204750)  # Stadium Mini UMPSA, part of the sports area


def _mid(a, b):
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)


# ---------------------------------------------------------------------------
# Positions used by the app. Status in each comment:
#   OK     = from a map listing
#   CHECK  = close, but adjust to the exact spot in Google Maps
#   TODO   = placeholder, paste the real spot from Google Maps
# How: Google Maps > right-click the spot > click the numbers to copy them >
#      paste as (lat, lon). Or click the spot on the app's Campus map.
# ---------------------------------------------------------------------------
LOCATIONS = {
    # cameras
    "sports_centre": (3.721444, 103.120722),  # OK    CAM-01 KSU · Sports Centre UMPSA
    "fim": (3.723749, 103.120500),            # OK    CAM-02 FIST · Faculty of Industrial Management
    "blok_xy": (3.720236, 103.124105),        # OK    CAM-03 Blok X / Y
    "kk2_kk4_between": _mid(_KK2, _KK4),      # OK    CAM-04 · between KK2 and KK4
    "payung_putih": (3.723778, 103.125361),   # OK    CAM-05 · Payung Putih, back of Kafe Pelajar
    # security posts
    "klinik_ump_side": (3.721757, 103.123299),   # OK  BKES post 1 · beside Klinik UMP
    "post_2": (3.728972, 103.124361),            # OK  BKES post 2 · near KK2
    # assembly points (open areas)
    "library_front": (3.722004, 103.120332),  # OK    open space in front of the library
    "kk1_front": (3.724446, 103.124646),      # OK    front of Kolej Kediaman 1
    "kk3_front": (3.723208, 103.124620),      # OK    front of Kolej Kediaman 3
    "kk2_field": (3.727630, 103.123490),      # OK    big field beside Kolej Kediaman 2
    "blok_z_front": (3.719597, 103.123780),   # OK    open space in front of Blok Z
}

# Open areas used for evacuation.
ASSEMBLY_POINTS = {
    "A1 Open space in front of the library": LOCATIONS["library_front"],
    "A2 Front of Kolej Kediaman 1": LOCATIONS["kk1_front"],
    "A3 Front of Kolej Kediaman 3": LOCATIONS["kk3_front"],
    "A4 Big field beside Kolej Kediaman 2": LOCATIONS["kk2_field"],
    "A5 Open space in front of Blok Z": LOCATIONS["blok_z_front"],
}

# Each simulated camera plays the files named after it. For CAM-01 these are
# demo_videos/cam01.mp4 (video) and demo_images/cam01.jpg (picture). Nothing to
# set here: add the file and it appears in the Watch section.
# "assembly" = list of open areas people near this camera may go to; the app
#              picks the safest-shortest one (empty list = choose among all).
# "colleges" = residential colleges it covers, for the college office number.
CAMERAS = [
    {"id": "CAM-01", "name": "KSU", "pos": LOCATIONS["sports_centre"],
     "assembly": ["A1 Open space in front of the library"],
     "colleges": []},
    {"id": "CAM-02", "name": "FIST", "pos": LOCATIONS["fim"],
     "assembly": ["A1 Open space in front of the library"],
     "colleges": []},
    {"id": "CAM-03", "name": "Blok X / Y", "pos": LOCATIONS["blok_xy"],
     "assembly": ["A5 Open space in front of Blok Z"],
     "colleges": []},
    {"id": "CAM-04", "name": "KK2 / KK4", "pos": LOCATIONS["kk2_kk4_between"],
     "assembly": ["A4 Big field beside Kolej Kediaman 2"],
     "colleges": ["KK2", "KK4"]},
    {"id": "CAM-05", "name": "KK1 / KK3 / Payung Putih", "pos": LOCATIONS["payung_putih"],
     "assembly": ["A2 Front of Kolej Kediaman 1", "A3 Front of Kolej Kediaman 3"],
     "colleges": ["KK1", "KK3"]},
]

# Security (BKES) posts. The patrol starts from the post nearest the fire.
SECURITY_POSTS = [
    {"name": "BKES post 1 · beside Klinik UMP (PKU)", "pos": LOCATIONS["klinik_ump_side"]},
    {"name": "BKES post 2 · near Kolej Kediaman 2", "pos": LOCATIONS["post_2"]},
]

FIRE_RADIUS_M = 60          # paths this close to the fire are blocked for evacuation
WALK_M_PER_MIN = 80         # average walking speed

# ---------------------------------------------------------------------------
# Response panel
# ---------------------------------------------------------------------------
# Numbers come from UMPSA's official flowchart "Carta Alir bagi Proses
# Penerimaan Panggilan Kecemasan di dalam Kampus" (UMP Gambang list).
# These are public office numbers. Do NOT add staff members' personal numbers.
EMERGENCY_LINE = {"name": "Talian Kecemasan UMP (BKES)", "number": "09-431 5005"}

CONTACTS = [
    {"name": "Bomba (emergency)", "number": "999"},
    {"name": "Bomba Gambang", "number": "09-539 3704"},
    {"name": "PKU · Klinik UMP", "number": "09-431 5052"},
    {"name": "Hospital", "number": "09-513 3333"},
    {"name": "Polis", "number": "09-548 3222"},
    {"name": "APM (Civil Defence)", "number": "09-517 1991"},
    {"name": "OSHMO", "number": "09-431 6765"},
]

# Residential college offices, shown when the alert camera covers a college.
COLLEGE_OFFICES = {
    "KK1": {"name": "Kolej Kediaman 1", "numbers": ["09-549 2703", "09-549 2533"]},
    "KK2": {"name": "Kolej Kediaman 2", "numbers": ["09-549 2560", "09-549 2534"]},
    "KK3": {"name": "Pejabat Residen Pelajar 3", "numbers": ["09-549 2673", "09-549 2675"]},
    "KK4": {"name": "Kolej Kediaman 4", "numbers": ["09-549 3362"]},
}

EVAC_TEMPLATE = (
    "AMARAN KEBAKARAN / FIRE ALERT – {location}. "
    "Keluar sekarang ke {assembly} (lebih kurang {minutes} minit berjalan kaki). "
    "Evacuate now to {assembly} (about {minutes} min walk). "
    "Avoid the area around {location} and follow instructions from BKES staff. "
    "– BKES UMPSA"
)
