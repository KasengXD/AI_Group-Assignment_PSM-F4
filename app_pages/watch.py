"""Section 1: the camera, the AI alert and the operator's decision."""
import html
from pathlib import Path

import cv2
import pandas as pd
import streamlit as st

from core import config as C
from core.detector import (AlertRule, camera_files, detect_frame, iter_video, load_model, max_conf,
                           model_available, read_image)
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


def frames(path: Path, picture: bool, stride: int):
    """Frames to check. A still picture is a clip with one frame."""
    if not picture:
        yield from iter_video(path, stride)
        return
    image = read_image(path.read_bytes())
    if image is not None:
        yield 0, 1, 0.0, image


@st.cache_data(show_spinner=False)
def first_frame(path: str, changed: float, picture: bool):
    """The picture, or the first frame of a clip (RGB). None if the file is broken.
    `changed` is the file's time stamp, so a replaced file is read again."""
    for _, _, _, frame in frames(Path(path), picture, 1):
        return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    return None


def preview(path: Path | None, picture: bool):
    return first_frame(str(path), path.stat().st_mtime, picture) if path else None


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


def change_source():
    # A new camera, video or picture starts fresh; the log keeps what already happened.
    st.session_state.incident = None
    st.session_state.clip_ended = False


# ----------------------------------------------------------------- parts ----
def heading(title: str, text: str) -> str:
    return (f'<div role="status"><h1>{html.escape(title)}</h1>'
            f'<p class="lead">{html.escape(text)}</p></div>')


def tiles(values: list[float], streak: int, needed: int, threshold: float, picture: bool = False) -> str:
    """One box for each frame in a row that the alert rule still needs."""
    if picture:
        label, count = f"Picture score needed: {threshold:.2f}", ""
    else:
        label, count = f"Frames in a row above {threshold:.2f}", f"{streak} of {needed}"
    shown = values[-streak:] if streak else []
    boxes = "".join(
        f'<span class="tile"><i style="height:{v * 100:.0f}%"></i>'
        f'<b>{v:.2f}</b></span>' for v in shown)
    boxes += '<span class="tile"></span>' * (needed - len(shown))
    # Many boxes get smaller text, and two rows where the space is narrow.
    many = needed > 6
    row = f'<div class="row{" many" if many else ""}" style="--all:{needed};--half:{(needed + 1) // 2}">'
    return (f'<div class="sw-tiles"><div class="head"><span>{label}</span>'
            f'<span>{count}</span></div>{row}{boxes}</div></div>')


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
        # Only cameras with a video or picture are offered (all, if no files exist yet)
        ids = [c["id"] for c in C.CAMERAS if camera_files(c["id"])] or [c["id"] for c in C.CAMERAS]
        cam_id = st.pills("Camera", ids, default=DEFAULT_CAMERA if DEFAULT_CAMERA in ids else ids[0],
                          required=True, key="camera",
                          format_func=lambda i: f"{i} {camera_by_id(i)['name']}",
                          label_visibility="collapsed", on_change=change_source,
                          disabled=status == "pending")
        camera = camera_by_id(cam_id)
        files = camera_files(cam_id)
        options = list(files) or ["Video"]  # only what this camera has
        source = st.pills("Play", options, default=options[0], required=True,
                          key=f"source_{cam_id}", on_change=change_source, disabled=status == "pending",
                          label_visibility="collapsed")
        picture = source.startswith("Picture")
        frame = preview(files.get(source), picture)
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
                threshold = st.slider("Alert threshold", *C.THRESHOLD_LIMITS, C.CONF_THRESHOLD, 0.05)
                needed = st.slider("Frames in a row for an alert", *C.ALERT_FRAMES_LIMITS, C.ALERT_FRAMES, disabled=picture)
                stride = st.slider("Check every Nth frame", *C.FRAME_STRIDE_LIMITS, C.FRAME_STRIDE, disabled=picture)
                if picture:
                    st.caption("A picture is checked once, so only the alert threshold is used.")
                    needed = 1
                st.button("Reset demo", on_click=reset_demo, width="stretch")
                if not C.COORDS_VERIFIED:
                    st.caption("Camera, assembly point and security post positions are "
                               "placeholders until they are set in core/config.py.")
            if inc and not inc["picture"]:
                with st.popover("Confidence chart"):
                    st.write("How sure the AI was in each frame, before the alert.")
                    confidence_chart(inc["history"])
        next_link("map", "Scroll for the campus map")

    with right, st.container(key="feed"):
        feed = st.empty()

    if status == "pending":
        seen = "in this picture" if inc["picture"] else f"after {inc['frames_needed']} frames in a row"
        text = heading(f"Possible fire at {inc['camera_id']}",
                       f"Fire {inc['fire']:.2f} and smoke {inc['smoke']:.2f} {seen}. "
                       "Is this a real fire? Check the picture before anyone is sent out.")
    elif status == "confirmed":
        text = heading(f"Fire confirmed at {inc['camera_id']}",
                       "The patrol and evacuation routes are on the map. Scroll down to respond.")
    elif status == "false":
        text = heading("Marked as a false alarm", "Saved to the log for model review. Monitoring continues.")
    elif not model_available():
        text = heading("No trained model", "Add your trained weights at models/best.pt.")
    elif frame is None:
        text = heading("No alerts yet", f"This camera has no working {source.lower()} yet.")
    elif st.session_state.clip_ended and picture:
        text = heading("No alert for this picture", "The AI did not see fire or smoke clearly enough to raise one.")
    elif st.session_state.clip_ended:
        text = heading("No alert in this clip", "The AI did not see fire or smoke for long enough to raise one.")
    else:
        text = heading("No alerts yet", "Press Start simulation to let the AI check this picture." if picture
                       else "Press Start simulation to play the camera and let the AI check it.")
    with title:
        words(text, dark=True)

    if inc:
        scores = [max(h["fire"], h["smoke"]) for h in inc["history"]]
        tile_box.html(tiles(scores, inc["frames_needed"], inc["frames_needed"], inc["history"][-1]["threshold"],
                            inc["picture"]))
        feed.image(inc["snapshot"], width="stretch",
                   caption=f"{inc['camera_id']}, {'picture' if inc['picture'] else 'frame ' + str(inc['frame'])}",
                   alt="Alert frame with boxes drawn by the AI")
    else:
        tile_box.html(tiles([], 0, needed, threshold, picture))
        if frame is not None:
            # dimmed until the clip plays
            feed.image((frame * 0.35).astype("uint8"), width="stretch",
                       caption=f"{camera['id']}, {source.lower()} ready",
                       alt="The picture to check" if picture else "First frame of the camera clip")
        else:
            name = cam_id.lower().replace("-", "")
            wanted = f"demo_images/{name}.jpg" if picture else f"demo_videos/{name}.mp4"
            feed.html(f'<div class="sw-nofeed"><p>No working {source.lower()} for this camera yet.<br>'
                      f'Add {wanted} to use it.</p></div>')

    if not start:
        return None
    return {"camera": camera, "path": files[source], "picture": picture, "threshold": threshold, "needed": needed,
            "stride": stride, "title": title, "tile_box": tile_box, "feed": feed}


def simulate(camera, path, picture, threshold, needed, stride, title, tile_box, feed) -> None:
    """Play the clip or picture, run the AI on it and raise an alert if the rule is met."""
    st.session_state.incident = None
    st.session_state.clip_ended = False
    st.html(f'<style>.st-key-sec_watch {{ background: {COLORS["navy"]} !important; }}</style>')
    with title:
        words(heading(f"Checking {camera['id']}",
                      "The AI is looking for fire and smoke in the picture." if picture
                      else "The AI is looking for fire and smoke, one frame at a time."), dark=True)
    tile_box.html(tiles([], 0, needed, threshold, picture))
    add_log(camera["id"], f"Simulation started from a {'picture' if picture else 'video'}")

    model = load_model(str(C.MODEL_PATH))
    rule = AlertRule(threshold, needed)
    history, scores = [], []
    for idx, _total, _fps, frame in frames(path, picture, stride):
        annotated, dets = detect_frame(model, frame, conf=min(C.DISPLAY_CONF, threshold))
        fire, smoke = max_conf(dets, "fire"), max_conf(dets, "smoke")
        history.append({"frame": idx, "fire": fire, "smoke": smoke, "threshold": threshold})
        scores.append(max(fire, smoke))
        alert = rule.update(fire, smoke)
        caption = f"{camera['id']}, {'picture' if picture else f'frame {idx}'}"
        feed.image(annotated, width="stretch", caption=caption,
                   alt="Camera frame with boxes drawn by the AI")
        tile_box.html(tiles(scores, rule.streak, needed, threshold, picture))
        if alert:
            new_incident(camera, fire, smoke, idx, annotated, needed, history, picture)
            add_log(camera["id"], f"Alert raised, fire {fire:.2f}, smoke {smoke:.2f}")
            break
    else:
        st.session_state.clip_ended = True
        add_log(camera["id"], "Picture checked, no alert" if picture else "Clip ended, no alert")
    st.rerun()
