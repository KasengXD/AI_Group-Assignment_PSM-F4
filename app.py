"""
ASAPWatch: UMPSA Gambang Campus Safety Watch
AI fire & smoke detection for campus CCTV (YOLO trained on D-Fire).

Run locally:   streamlit run app.py

The app is one long page made of six full-screen sections. Scrolling snaps from
one section to the next, and the icon strip on the left jumps to any of them.
Each section lives in its own file in app_pages/.
"""
import streamlit as st

st.set_page_config(
    page_title="ASAPWatch: UMPSA Gambang Campus Safety Watch",
    page_icon=":material/local_fire_department:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from app_pages import about, campus_map, detect, respond, results, watch  # noqa: E402
from core.nav import icon_strip  # noqa: E402
from core.state import init_state  # noqa: E402
from core.theme import inject_css  # noqa: E402

init_state()
inject_css()
icon_strip()

with st.container(key="sec_watch"):
    simulation = watch.render()
with st.container(key="sec_map"):
    campus_map.render()
with st.container(key="sec_respond"):
    respond.render()
with st.container(key="sec_detect"):
    detect.render()
with st.container(key="sec_results"):
    results.render()
with st.container(key="sec_about"):
    about.render()

# Runs last, so every section is already on screen while the clip plays.
if simulation:
    watch.simulate(**simulation)
