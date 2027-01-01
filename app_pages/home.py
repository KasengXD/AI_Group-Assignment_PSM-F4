import streamlit as st

from core import config as C
from core.theme import COLORS, disclaimer, inject_css, page_header

inject_css()
page_header(
    "About this project",
    "ASAPWatch: UMPSA Gambang Campus Safety Watch · AI fire & smoke detection for campus CCTV · "
    "BSD3513 Introduction to Artificial Intelligence",
    tag=None,
)
disclaimer()

left, right = st.columns([1.6, 1], gap="large")

with left:
    st.subheader("The problem")
    st.markdown(
        """
Fires near UMPSA are a real risk. Peat and open-burning fires are common around
**Pekan** and **Kuantan**, and the **Gebeng** industrial area near the Gambang
campus has had serious fires. On campus, labs, workshops and hostels add their
own fire risks.

Security staff cannot watch every camera at once. This prototype uses AI to
watch the feeds, raises an alert when it sees fire or smoke, and helps the
security team respond.
"""
    )

    st.subheader("How it works")
    steps = [
        ("1 · Detect", "A YOLO model trained on the D-Fire dataset finds fire and smoke in each camera frame."),
        ("2 · Filter", f"An alert is raised only if fire or smoke stays above {C.CONF_THRESHOLD:.2f} "
                       f"confidence for {C.ALERT_FRAMES} processed frames in a row, which cuts false alarms."),
        ("3 · Confirm", "A security officer checks the feed and confirms the fire or marks a false alarm."),
        ("4 · Respond", "The console shows a patrol route, an evacuation route (Dijkstra search on "
                        "OpenStreetMap paths), who to call, and a ready-to-send evacuation message."),
    ]
    cols = st.columns(2)
    for i, (title, text) in enumerate(steps):
        with cols[i % 2]:
            st.markdown(
                f'<div class="sw-card"><b style="color:{COLORS["blue"]}">{title}</b><br>{text}</div>',
                unsafe_allow_html=True,
            )

    st.subheader("Pages")
    st.page_link("app_pages/campus_watch.py", label="Campus Watch · security console (main page)",
                 icon=":material/shield:")
    st.page_link("app_pages/detect.py", label="Detect · test the model on an image or video",
                 icon=":material/search:")
    st.page_link("app_pages/performance.py", label="Model Performance · test results",
                 icon=":material/monitoring:")

with right:
    st.subheader("Setup status")
    videos = sorted(C.DEMO_VIDEO_DIR.glob("*.mp4")) if C.DEMO_VIDEO_DIR.exists() else []
    checks = [
        ("Trained model (models/best.pt)", C.MODEL_PATH.exists()),
        (f"Demo videos ({len(videos)} found)", len(videos) > 0),
        ("Campus walking paths (data/umpsa_walk.graphml)", C.GRAPH_PATH.exists()),
        ("Test results (results/metrics.json)", (C.RESULTS_DIR / "metrics.json").exists()),
        ("Coordinates checked (core/config.py)", C.COORDS_VERIFIED),
        ("UMPSA logo (assets/umpsa_logo.png)", C.LOGO_PATH.exists()),
    ]
    for label, ok in checks:
        icon = ":material/check_circle:" if ok else ":material/radio_button_unchecked:"
        st.markdown(f"{icon} {label}")
    st.caption("Everything not ticked is explained in README.md.")

    st.subheader("Limitations")
    st.markdown(
        """
- Camera feeds are **simulated** with D-Fire videos, not live UMPSA CCTV.
- The model is trained on D-Fire images, not UMPSA footage.
- Routes are **indicative**, based on OpenStreetMap paths and assumed assembly points.
- The tool supports security staff; a person always confirms before action.
"""
    )
