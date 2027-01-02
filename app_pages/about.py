"""Section 6: what the project is, how it works and its limits."""
import streamlit as st

from core import config as C
from core.detector import camera_files
from core.theme import DISCLAIMER, words

STEPS = [
    ("Detect", "A YOLO model trained on the D-Fire dataset finds fire and smoke in each camera frame."),
    ("Filter", f"It alerts only after {C.ALERT_FRAMES} processed frames in a row above "
               f"{C.CONF_THRESHOLD:.2f}, which cuts false alarms."),
    ("Confirm", "A security officer checks the picture, then confirms the fire or marks a false alarm."),
    ("Respond", "The app shows both routes, who to call and a ready-to-send evacuation message."),
]


def setup_checks() -> list[tuple[str, bool]]:
    ready = sum(bool(camera_files(c["id"])) for c in C.CAMERAS)
    return [
        ("Trained model (models/best.pt)", C.MODEL_PATH.exists()),
        (f"Camera videos or pictures ({ready} of {len(C.CAMERAS)} cameras)", ready == len(C.CAMERAS)),
        ("Campus walking paths (data/umpsa_walk.graphml)", C.GRAPH_PATH.exists()),
        ("Test results (results/metrics.json)", (C.RESULTS_DIR / "metrics.json").exists()),
        ("Coordinates checked (core/config.py)", C.COORDS_VERIFIED),
        ("UMPSA logo (assets/umpsa_logo.png)", C.LOGO_PATH.exists()),
    ]


def render() -> None:
    with st.container(key="text_about"):
        words('<h1>Security staff cannot watch every camera at once</h1>'
              '<p class="lead">Fires in hostels, labs and workshops on the UMPSA Gambang campus can grow before '
              "anyone notices them on CCTV. ASAPWatch watches the feeds and helps the security team respond.</p>",
              dark=True)
        words('<ol class="sw-steps">' + "".join(
            f"<li><h3>{title}</h3><p>{text}</p></li>" for title, text in STEPS) + "</ol>", dark=True)
        words('<p class="small" style="max-width:60em">The model learned from D-Fire images, not UMPSA footage. '
              "Camera feeds are simulated. Routes are indicative, based on OpenStreetMap paths and assumed "
              "assembly points. A person always confirms before any action.</p>"
              f'<p class="small" style="max-width:60em;margin-top:8px">{DISCLAIMER}</p>', dark=True)
        with st.container(key="setup_status"):
            with st.popover("Setup status"):
                for label, ok in setup_checks():
                    st.markdown(f"{':material/check_circle:' if ok else ':material/radio_button_unchecked:'} {label}")
                st.caption("Everything not ticked is explained in README.md.")
        st.html('<div class="sw dark sw-foot"><p style="font-weight:600">BSD3513 Introduction to Artificial '
                'Intelligence. <a class="goto-watch" href="#watch" style="color:#FDD301">Back to Watch</a></p></div>')
