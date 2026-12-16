"""
ASAPWatch: UMPSA Gambang Campus Safety Watch
AI fire & smoke detection for campus CCTV (YOLO trained on D-Fire).

Run locally:   streamlit run app.py
"""
import streamlit as st

st.set_page_config(
    page_title="ASAPWatch: UMPSA Gambang Campus Safety Watch",
    page_icon=":material/local_fire_department:",
    layout="wide",
)

from core.theme import show_logo  # noqa: E402  (after set_page_config)

show_logo()

# Campus Watch (the security console) is the main page and opens first.
# The explanation page sits at the end as "About".
pages = {
    "Security": [
        st.Page("app_pages/campus_watch.py", title="Campus Watch", icon=":material/shield:",
                default=True),
    ],
    "AI model": [
        st.Page("app_pages/detect.py", title="Detect", icon=":material/search:"),
        st.Page("app_pages/performance.py", title="Model Performance",
                icon=":material/monitoring:"),
    ],
    "Project": [
        st.Page("app_pages/home.py", title="About", icon=":material/info:"),
    ],
}
st.navigation(pages).run()
