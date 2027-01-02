"""Section 6: what the project is, how it works and its limits."""
import streamlit as st

from core import config as C
from core.theme import DISCLAIMER, words

STEPS = [
    ("Detect", "A YOLO model trained on the D-Fire dataset finds fire and smoke in each camera frame."),
    ("Filter", f"It alerts only after {C.ALERT_FRAMES} processed frames in a row above "
               f"{C.CONF_THRESHOLD:.2f}, which cuts false alarms."),
    ("Confirm", "A security officer checks the picture, then confirms the fire or marks a false alarm."),
    ("Respond", "The app shows both routes, who to call and a ready-to-send evacuation message."),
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
        st.html('<div class="sw dark sw-foot"><p style="font-weight:600">BSD3513 Introduction to Artificial '
                'Intelligence. <a class="goto-watch" href="#watch" style="color:#FDD301">Back to Watch</a></p></div>')
