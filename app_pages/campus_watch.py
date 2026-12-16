import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

from core import config as C
from core.detector import (AlertRule, detect_frame, iter_video, load_model, max_conf,
                           model_available)
from core.maps import campus_map
from core.notify import send_message, telegram_configured
from core.routing import (evacuation_route, haversine_m, load_graph, shortest_route,
                          straight_line, walking_paths)
from core.state import add_log, init_state, log_frame, new_incident, reset_demo
from core.theme import COLORS, banner, disclaimer, inject_css, page_header

init_state()
inject_css()
page_header("ASAPWatch: UMPSA Gambang Campus Safety Watch",
            "Security console · AI detects, a person confirms, the team responds")
disclaimer()



@st.cache_resource(show_spinner="Loading campus paths…")
def get_graph():
    return load_graph(C.GRAPH_PATH) if C.GRAPH_PATH.exists() else None


@st.cache_resource(show_spinner=False)
def get_paths():
    G = get_graph()
    return walking_paths(G) if G is not None else None


def camera_by_id(cam_id: str) -> dict:
    return next(c for c in C.CAMERAS if c["id"] == cam_id)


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


def mark_false_alarm():
    inc = st.session_state.incident
    inc["status"] = "false"
    add_log(inc["camera_id"], "Marked as false alarm by operator")


def send_evacuation(text: str):
    ok, note = send_message(text)
    inc = st.session_state.incident
    if ok:
        st.session_state.message_sent = True
    add_log(inc["camera_id"], f"Evacuation message: {note}")


# -------------------------------------------------------------- sidebar ----
with st.sidebar:
    st.header("Simulation")
    labels = {f"{c['id']} · {c['name']}": c for c in C.CAMERAS}
    camera = labels[st.selectbox("Camera feed to play", list(labels), index=2)]
    threshold = st.slider("Alert threshold", 0.10, 0.95, C.CONF_THRESHOLD, 0.05)
    frames_needed = st.slider("Frames in a row for an alert", 1, 15, C.ALERT_FRAMES)
    stride = st.slider("Process every Nth frame", 1, 10, C.FRAME_STRIDE)
    st.button("Reset demo", on_click=reset_demo, width="stretch")
    if not C.COORDS_VERIFIED:
        st.caption("Camera, assembly point and security post positions are placeholders "
                   "until they are set in core/config.py.")

inc = st.session_state.incident
status = inc["status"] if inc else None

# --------------------------------------------------------------- banner ----
if status == "pending":
    banner("pending", f"POSSIBLE FIRE · {inc['camera_id']} {inc['camera_name']}",
           f"{inc['time']} · fire {inc['fire']:.2f}, smoke {inc['smoke']:.2f} for "
           f"{inc['frames_needed']} frames in a row · check the feed and confirm")
elif status == "confirmed":
    banner("confirmed", f"FIRE CONFIRMED · {inc['camera_id']} {inc['camera_name']}",
           "Response in progress · patrol and evacuation routes are on the map")
elif status == "false":
    banner("false", f"MARKED AS FALSE ALARM · {inc['camera_id']}",
           "Saved to the log for model review · monitoring continues")
else:
    banner("ok", "All cameras normal", "Choose a camera in the sidebar and press Start simulation")

left, mid = st.columns([1, 1.5], gap="large")

# ------------------------------------------------------------ left: feed ----
with left:
    shown = camera_by_id(inc["camera_id"]) if inc else camera
    st.markdown(f"#### {shown['id']} · {shown['name']}")
    feed_ph, chart_ph, streak_ph = st.empty(), st.empty(), st.empty()

    if inc:
        feed_ph.image(inc["snapshot"], width="stretch",
                      caption=f"Alert frame {inc['frame']} · {inc['time']}")
        chart_ph.line_chart(pd.DataFrame(inc["history"]).set_index("frame"), height=170,
                            color=[COLORS["red"], COLORS["grey"], COLORS["blue"]])
    else:
        feed_ph.info("Feed idle. Press Start simulation to play the selected camera.")

    video_path = C.DEMO_VIDEO_DIR / camera["video"]
    have_model, have_video = model_available(), video_path.exists()
    if not have_model:
        st.warning("No trained model at models/best.pt.")
    if not have_video:
        st.warning(f"Demo video missing: demo_videos/{camera['video']}")

    if status == "pending":
        st.markdown("**Is this a real fire?** Check the feed before anyone is sent out.")
        b1, b2 = st.columns(2)
        b1.button("Confirm fire", type="primary", on_click=confirm_fire, width="stretch")
        b2.button("False alarm", on_click=mark_false_alarm, width="stretch")

    start = st.button("Start simulation", width="stretch",
                      type="secondary" if status == "pending" else "primary",
                      disabled=not (have_model and have_video) or status == "pending")

# -------------------------------------------------------------- mid: map ----
with mid:
    st.markdown("#### Campus map")
    m = campus_map(inc["camera_id"] if inc else None, status,
                   inc["patrol"] if inc else None, inc["evac"] if inc else None,
                   paths=get_paths())
    st_folium(m, height=500, use_container_width=True, returned_objects=[],
              key="campus_map")
    st.caption("Green: camera normal · Red: alert · Blue flags: assembly points · "
               "Dark blue shields: security posts · Grey lines: walking paths · "
               "Orange line: patrol route · Blue dashed line: evacuation route")
    if get_graph() is None:
        st.info("Walking paths not added yet, so routes are straight lines. Run "
                "`python scripts/build_campus_graph.py` once to add data/umpsa_walk.graphml.")
    if status == "confirmed":
        p, e = inc["patrol"], inc["evac"]
        st.markdown(
            f"**Patrol route:** from {inc.get('patrol_from', 'security post')} · "
            f"{p['length_m']:.0f} m · about "
            f"{max(1, round(p['length_m'] / C.WALK_M_PER_MIN))} min on foot  \n"
            f"**Evacuation:** to {e['assembly_point']} · {e['length_m']:.0f} m · about "
            f"{max(1, round(e['length_m'] / C.WALK_M_PER_MIN))} min"
        )
        if p.get("straight_line") or e.get("straight_line"):
            st.caption("Straight lines shown because the walking paths file is missing.")
        else:
            st.caption("Routes found with A* search along OpenStreetMap walking paths. "
                       f"Paths within {C.FIRE_RADIUS_M} m of the fire are avoided "
                       "for evacuation. Routes are indicative only.")

# -------------------------------------------------- second row: response ----
confirmed = status == "confirmed"
st.markdown("#### Response")
r_call, r_msg = st.columns([1.4, 1], gap="large")


def _tel(num: str) -> str:
    digits = "".join(ch for ch in num if ch.isdigit())
    return f"[{num}](tel:{digits})" if digits else num


with r_call:
    st.markdown("**Who to call**")
    e = C.EMERGENCY_LINE
    st.markdown(f"**{e['name']} · {_tel(e['number'])}**")
    focus = camera_by_id(inc["camera_id"]) if inc else camera
    entries = []
    for code in focus.get("colleges", []):
        office = C.COLLEGE_OFFICES[code]
        nums = " / ".join(_tel(n) for n in office["numbers"])
        entries.append(f"{office['name']} ({code})  \n{nums}")
    entries += [f"{c['name']}  \n{_tel(c['number'])}" for c in C.CONTACTS]
    half = (len(entries) + 1) // 2
    col_a, col_b = st.columns(2)
    for col, part in ((col_a, entries[:half]), (col_b, entries[half:])):
        with col:
            for entry in part:
                st.markdown(entry)

with r_msg:
    st.markdown("**Evacuation message**")
    if confirmed:
        e = inc["evac"]
        default = C.EVAC_TEMPLATE.format(
            location=inc["camera_name"], assembly=e["assembly_point"],
            minutes=max(1, round(e["length_m"] / C.WALK_M_PER_MIN)))
        msg = st.text_area("Message to residents", value=default, height=150,
                           key=f"msg_{inc['camera_id']}_{inc['time']}")
        sent = st.session_state.message_sent
        st.button("Sent" if sent else "Send to residents", on_click=send_evacuation,
                  args=(msg,), type="primary", width="stretch", disabled=sent)
        st.caption("Sends to the Telegram test group." if telegram_configured()
                   else "Demo mode: sending is simulated (no Telegram secrets set).")
    else:
        st.caption("Available after the operator confirms a fire.")

# ------------------------------------------------------------ alert log ----
st.markdown("#### Alert log")
log_df = log_frame()
if log_df.empty:
    st.caption("No events yet.")
else:
    st.dataframe(log_df, hide_index=True, width="stretch")
    st.download_button("Download log (CSV)", log_df.to_csv(index=False).encode(),
                       "alert_log.csv", "text/csv")

# ----------------------------------------------------------- simulation ----
# Runs last so the map and response panel are already on screen.
if start:
    model = load_model(str(C.MODEL_PATH))
    rule = AlertRule(threshold, frames_needed)
    add_log(camera["id"], "Simulation started")
    history, triggered = [], False
    for idx, total, fps, frame in iter_video(video_path, stride):
        annotated, dets = detect_frame(model, frame, conf=min(C.DISPLAY_CONF, threshold))
        fire, smoke = max_conf(dets, "fire"), max_conf(dets, "smoke")
        history.append({"frame": idx, "fire": fire, "smoke": smoke, "threshold": threshold})
        alert = rule.update(fire, smoke)
        feed_ph.image(annotated, caption=f"{camera['id']} · frame {idx} / {total}",
                      width="stretch")
        chart_ph.line_chart(pd.DataFrame(history).set_index("frame"), height=170,
                            color=[COLORS["red"], COLORS["grey"], COLORS["blue"]])
        streak_ph.caption(f"Frames in a row above {threshold:.2f}: "
                          f"{rule.streak} / {frames_needed}")
        if alert:
            new_incident(camera, fire, smoke, idx, annotated, frames_needed, history)
            add_log(camera["id"], f"Alert raised · fire {fire:.2f}, smoke {smoke:.2f}")
            triggered = True
            break
    if triggered:
        st.rerun()
    else:
        add_log(camera["id"], "Clip ended · no alert")
        streak_ph.success("Clip ended with no alert.")
