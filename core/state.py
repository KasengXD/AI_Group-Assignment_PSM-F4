"""Session state for the security console: current incident and log."""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st


def init_state() -> None:
    ss = st.session_state
    ss.setdefault("incident", None)   # dict, see new_incident()
    ss.setdefault("log", [])          # list of {"time", "camera", "event"}
    ss.setdefault("message_sent", False)
    ss.setdefault("clip_ended", False)  # last clip finished without an alert


def now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def add_log(camera: str, event: str) -> None:
    st.session_state.log.append({"time": now(), "camera": camera, "event": event})


def log_frame() -> pd.DataFrame:
    rows = list(reversed(st.session_state.log))
    return pd.DataFrame(rows, columns=["time", "camera", "event"])


def new_incident(camera: dict, fire: float, smoke: float, frame_idx: int, snapshot,
                 frames_needed: int, history: list[dict], picture: bool = False) -> None:
    st.session_state.incident = {
        "camera_id": camera["id"],
        "camera_name": camera["name"],
        "time": now(),
        "fire": fire,
        "smoke": smoke,
        "frame": frame_idx,
        "frames_needed": frames_needed,
        "picture": picture,        # started from a still picture, not a video
        "history": list(history),
        "snapshot": snapshot,      # RGB numpy array
        "status": "pending",       # pending -> confirmed | false
        "patrol": None,
        "evac": None,
    }
    st.session_state.message_sent = False


def reset_demo() -> None:
    st.session_state.incident = None
    st.session_state.log = []
    st.session_state.message_sent = False
    st.session_state.clip_ended = False
