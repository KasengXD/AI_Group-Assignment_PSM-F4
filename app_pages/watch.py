"""Section 1: the camera, the AI alert and the operator's decision."""
import html

import cv2
import pandas as pd
import streamlit as st

from core import config as C
from core.detector import (AlertRule, detect_frame, iter_video, load_model, max_conf,
                           model_available)
from core.nav import next_link, scroll_to
from core.routing import (evacuation_route, haversine_m, load_graph, shortest_route,
                          straight_line)
from core.state import add_log, new_incident, reset_demo
from core.theme import COLORS, words

DEFAULT_CAMERA = "CAM-05"
BACKGROUND = {"pending": COLORS["wine"], "confirmed": COLORS["red"]}


def camera_by_id(cam_id: str) -> dict:
    return next(c for c in C.CAMERAS if c["id"] == cam_id)


@st.cache_resource(show_spinner="Loading campus paths…")
def get_graph():
    return load_graph(C.GRAPH_PATH) if C.GRAPH_PATH.exists() else None


@st.cache_data(show_spinner=False)
def first_frame(path: str, changed: float):
    """First picture of a clip (RGB), or None if the clip is missing or broken.
    `changed` is the file's time stamp, so a replaced clip is read again."""
    for _, _, _, frame in iter_video(path, 1):
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return None


def preview(camera: dict):
    path = C.DEMO_VIDEO_DIR / camera["video"]
    return first_frame(str(path), path.stat().st_mtime) if path.exists() else None


# ------------------------------------------------------------ callbacks ----
def confirm_fire():
    inc = st.session_state.incident
    inc["status"] = "confirmed"
    add_log(inc["camera_id"], "Confirmed as fire by operator")

    cam = camera_by_id(inc["camera_id"])
    # Use the camera's assigned assembly point; if none, choose among all.
    names = cam.get("assembly") or list(C.ASSEMBLY_POINTS)
    targets = {n: C.ASSEMBLY_POINTS[n] for n in names}
    # Patrol starts from the nearest security post.
    post = min(C.SECURITY_POSTS, key=lambda p: haversine_m(*p["pos"], *cam["pos"]))
    inc["patrol_from"] = post["name"]
    G = get_graph()
    if G is not None:
        inc["patrol"] = shortest_route(G, post["pos"], cam["pos"])
        inc["evac"] = evacuation_route(G, cam["pos"], targets, C.FIRE_RADIUS_M)
    if inc["patrol"] is None:
        inc["patrol"] = straight_line(post["pos"], cam["pos"])
    if inc["evac"] is None:
        name, pos = min(targets.items(),
                        key=lambda kv: haversine_m(*cam["pos"], *kv[1]))
        inc["evac"] = {**straight_line(cam["pos"], pos), "assembly_point": name}
    scroll_to("map")


def mark_false_alarm():
    inc = st.session_state.incident
    inc["status"] = "false"
    add_log(inc["camera_id"], "Marked as false alarm by operator")


def change_camera():
    # A new camera starts fresh; the log keeps what already happened.
    st.session_state.incident = None
    st.session_state.clip_ended = False


# ----------------------------------------------------------------- parts ----
def heading(title: str, text: str) -> str:
    return (f'<div role="status"><h1>{html.escape(title)}</h1>'
            f'<p class="lead">{html.escape(text)}</p></div>')


def tiles(values: list[float], streak: int, needed: int, threshold: float) -> str:
    """One box for each frame in a row that the alert rule still needs."""
    shown = values[-streak:] if streak else []
    boxes = "".join(
        f'<span class="tile"><i style="height:{v * 100:.0f}%"></i>'
        f'<b>{v:.2f}</b></span>' for v in shown)
    boxes += '<span class="tile"></span>' * (needed - len(shown))
    # Many boxes get smaller text, and two rows where the space is narrow.
    many = needed > 6
    row = f'<div class="row{" many" if many else ""}" style="--all:{needed};--half:{(needed + 1) // 2}">'
    return (f'<div class="sw-tiles"><div class="head"><span>Frames in a row above {threshold:.2f}'
            f'</span><span>{streak} of {needed}</span></div>{row}{boxes}</div></div>')


def confidence_chart(history: list[dict], where=st) -> None:
    where.line_chart(pd.DataFrame(history).set_index("frame"), height=240,
                     color=[COLORS["red"], COLORS["teal"], COLORS["blue"]])


def render() -> dict | None:
    """Draw the section. Returns what simulate() needs if Start was pressed."""
    inc = st.session_state.incident
    status = inc["status"] if inc else None
    st.html(f'<style>.st-key-sec_watch {{ background: {BACKGROUND.get(status, COLORS["navy"])}; }}</style>')

    left, right = st.columns([1.75, 1], gap=None)
    with left, st.container(key="text_watch"):
        words('<p class="small">ASAPWatch, UMPSA Gambang campus. Simulated CCTV feeds.</p>', dark=True)
        title = st.empty()
        ids = [c["id"] for c in C.CAMERAS]
        cam_id = st.pills("Camera", ids, default=DEFAULT_CAMERA, required=True, key="camera",
                          format_func=lambda i: f"{i} {camera_by_id(i)['name']}",
                          label_visibility="collapsed", on_change=change_camera,
                          disabled=status == "pending")
        camera = camera_by_id(cam_id)
        frame = preview(camera)
        ready = model_available() and frame is not None
        tile_box = st.empty()

        start = False
        with st.container(key="watch_buttons", horizontal=True):
            if status == "pending":
                st.button("Confirm fire", key="confirm", on_click=confirm_fire)
                st.button("False alarm", key="false_alarm", on_click=mark_false_alarm)
            else:
                start = st.button("Play again" if inc else "Start simulation", key="start",
                                  disabled=not ready)
            with st.popover("Alert settings", disabled=status == "pending"):
                threshold = st.slider("Alert threshold", 0.10, 0.95, C.CONF_THRESHOLD, 0.05)
                needed = st.slider("Frames in a row for an alert", 1, 15, C.ALERT_FRAMES)
                stride = st.slider("Check every Nth frame", 1, 10, C.FRAME_STRIDE)
                st.button("Reset demo", on_click=reset_demo, width="stretch")
                if not C.COORDS_VERIFIED:
                    st.caption("Camera, assembly point and security post positions are "
                               "placeholders until they are set in core/config.py.")
            if inc:
                with st.popover("Confidence chart"):
                    st.write("How sure the AI was in each frame, before the alert.")
                    confidence_chart(inc["history"])
        next_link("map", "Scroll for the campus map")

    with right, st.container(key="feed"):
        feed = st.empty()

    if status == "pending":
        text = heading(f"Possible fire at {inc['camera_id']}",
                       f"Fire {inc['fire']:.2f} and smoke {inc['smoke']:.2f} after {inc['frames_needed']} "
                       "frames in a row. Is this a real fire? Check the picture before anyone is sent out.")
    elif status == "confirmed":
        text = heading(f"Fire confirmed at {inc['camera_id']}",
                       "The patrol and evacuation routes are on the map. Scroll down to respond.")
    elif status == "false":
        text = heading("Marked as a false alarm", "Saved to the log for model review. Monitoring continues.")
    elif not model_available():
        text = heading("No trained model", "Add your trained weights at models/best.pt.")
    elif frame is None:
        text = heading("No alerts yet", "This camera has no working demo video yet.")
    elif st.session_state.clip_ended:
        text = heading("No alert in this clip", "The AI did not see fire or smoke for long enough to raise one.")
    else:
        text = heading("No alerts yet", "Press Start simulation to play the camera and let the AI check it.")
    with title:
        words(text, dark=True)

    if inc:
        scores = [max(h["fire"], h["smoke"]) for h in inc["history"]]
        tile_box.html(tiles(scores, inc["frames_needed"], inc["frames_needed"], inc["history"][-1]["threshold"]))
        feed.image(inc["snapshot"], width="stretch", caption=f"{inc['camera_id']}, frame {inc['frame']}",
                   alt="Alert frame with boxes drawn by the AI")
    else:
        tile_box.html(tiles([], 0, needed, threshold))
        if frame is not None:
            # dimmed until the clip plays
            feed.image((frame * 0.35).astype("uint8"), width="stretch",
                       caption=f"{camera['id']}, ready to play", alt="First frame of the camera clip")
        else:
            feed.html('<div class="sw-nofeed"><p>No working demo video for this camera yet.<br>'
                      f'Add demo_videos/{html.escape(camera["video"])} to use it.</p></div>')

    if not start:
        return None
    return {"camera": camera, "threshold": threshold, "needed": needed, "stride": stride,
            "title": title, "tile_box": tile_box, "feed": feed}


def simulate(camera, threshold, needed, stride, title, tile_box, feed) -> None:
    """Play the clip, run the AI on it and raise an alert if the rule is met."""
    st.session_state.incident = None
    st.session_state.clip_ended = False
    st.html(f'<style>.st-key-sec_watch {{ background: {COLORS["navy"]} !important; }}</style>')
    with title:
        words(heading(f"Checking {camera['id']}",
                      "The AI is looking for fire and smoke, one frame at a time."), dark=True)
    tile_box.html(tiles([], 0, needed, threshold))
    add_log(camera["id"], "Simulation started")

    model = load_model(str(C.MODEL_PATH))
    rule = AlertRule(threshold, needed)
    history, scores = [], []
    for idx, _total, _fps, frame in iter_video(C.DEMO_VIDEO_DIR / camera["video"], stride):
        annotated, dets = detect_frame(model, frame, conf=min(C.DISPLAY_CONF, threshold))
        fire, smoke = max_conf(dets, "fire"), max_conf(dets, "smoke")
        history.append({"frame": idx, "fire": fire, "smoke": smoke, "threshold": threshold})
        scores.append(max(fire, smoke))
        alert = rule.update(fire, smoke)
        feed.image(annotated, width="stretch", caption=f"{camera['id']}, frame {idx}",
                   alt="Camera frame with boxes drawn by the AI")
        tile_box.html(tiles(scores, rule.streak, needed, threshold))
        if alert:
            new_incident(camera, fire, smoke, idx, annotated, needed, history)
            add_log(camera["id"], f"Alert raised, fire {fire:.2f}, smoke {smoke:.2f}")
            break
    else:
        st.session_state.clip_ended = True
        add_log(camera["id"], "Clip ended, no alert")
    st.rerun()
