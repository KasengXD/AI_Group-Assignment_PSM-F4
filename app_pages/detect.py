"""Section 4: try the model on an image or a short video."""
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from core import config as C
from core.detector import (AlertRule, decode_image, detect_frame, iter_video, load_model,
                           max_conf, model_available)
from core.nav import next_link
from core.theme import COLORS, words

IMAGES = (".jpg", ".jpeg", ".png", ".webp")
VIDEOS = (".mp4", ".mov", ".avi", ".mkv")
UPLOAD = "Upload my own"


def sample_files(folder: Path, exts: tuple[str, ...]) -> list[Path]:
    if not folder.exists():
        return []
    # very small files are broken copies
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in exts and p.stat().st_size > 1024)


@st.cache_data(show_spinner=False, max_entries=8)
def read_image(data: bytes):
    """Image as BGR, made smaller if it is a large phone photo."""
    import cv2
    img = decode_image(data)
    if img is not None and max(img.shape[:2]) > 1600:
        scale = 1600 / max(img.shape[:2])
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return img


@st.cache_data(show_spinner="Checking the picture…", max_entries=16)
def check_image(data: bytes, conf: float):
    return detect_frame(load_model(str(C.MODEL_PATH)), read_image(data), conf=conf)


def image_tool(view, conf: float, threshold: float) -> None:
    samples = sample_files(C.DEMO_IMAGE_DIR, IMAGES)
    names = [f"Sample {i + 1}" for i in range(len(samples))]
    source = st.pills("Picture", names + [UPLOAD], default=(names + [UPLOAD])[0], required=True,
                      key="image_source", label_visibility="collapsed")
    if source == UPLOAD:
        up = st.file_uploader("Upload an image", type=[e[1:] for e in IMAGES], key="image_file")
        data = up.getvalue() if up else None
    else:
        data = samples[names.index(source)].read_bytes()
    if data is None:
        view.html('<div class="sw-nofeed"><p>Your picture appears here.</p></div>')
        return
    image = read_image(data)
    if image is None:
        st.error("That file could not be read as an image.")
        return

    # The model takes a few seconds to load, so it waits for the first press.
    if st.button("Check this picture", type="primary", key="check_image"):
        st.session_state.detect_on = True
    if not st.session_state.get("detect_on"):
        view.image(image[:, :, ::-1], width="stretch", alt="The picture to check")
        return

    annotated, dets = check_image(data, conf)
    boxes = st.toggle("Show the AI boxes", value=True)
    view.image(annotated if boxes else image[:, :, ::-1], width="stretch",
               alt="The picture with boxes drawn by the AI" if boxes else "The picture to check")
    fire, smoke = max_conf(dets, "fire"), max_conf(dets, "smoke")
    if max(fire, smoke) >= threshold:
        result = "Fire and smoke detected" if min(fire, smoke) >= threshold else (
            "Fire detected" if fire > smoke else "Smoke detected")
    elif dets:
        result = f"Only a weak detection, below {threshold:.2f}"
    else:
        result = "No fire or smoke detected"
    words(f'<div role="status"><h3 style="font-size:24px">{result}</h3>'
          + (f"<p>Fire {fire:.2f}, smoke {smoke:.2f}</p>" if dets else "") + "</div>")
    if dets:
        with st.expander(f"All {len(dets)} boxes" if len(dets) > 1 else "Box details"):
            st.dataframe(pd.DataFrame(dets), hide_index=True, width="stretch")


def video_tool(view, conf: float, threshold: float, needed: int) -> None:
    samples = sample_files(C.DEMO_VIDEO_DIR, VIDEOS)
    names = [p.stem for p in samples]
    source = st.pills("Video", names + [UPLOAD], default=(names + [UPLOAD])[0], required=True,
                      key="video_source", label_visibility="collapsed")
    path = None
    if source == UPLOAD:
        up = st.file_uploader("Upload a short video (10 to 30 seconds works best)",
                              type=[e[1:] for e in VIDEOS], key="video_file")
        if up:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=Path(up.name).suffix)
            tmp.write(up.getvalue())
            tmp.close()
            path = tmp.name
    else:
        path = str(samples[names.index(source)])

    stride = st.slider("Check every Nth frame", 1, 10, C.FRAME_STRIDE, key="detect_stride")
    run = st.button("Check this video", type="primary", disabled=path is None)
    if not run:
        view.html('<div class="sw-nofeed"><p>Press Check this video to start.</p></div>')
        return

    model = load_model(str(C.MODEL_PATH))
    rule = AlertRule(threshold, needed)
    history, first_single, first_rule = [], None, None
    progress, chart = st.progress(0.0), st.empty()
    for idx, total, _fps, frame in iter_video(path, stride):
        annotated, dets = detect_frame(model, frame, conf=min(conf, threshold))
        fire, smoke = max_conf(dets, "fire"), max_conf(dets, "smoke")
        history.append({"frame": idx, "fire": fire, "smoke": smoke, "threshold": threshold})
        if first_single is None and max(fire, smoke) >= threshold:
            first_single = idx
        if rule.update(fire, smoke) and first_rule is None:
            first_rule = idx
        view.image(annotated, caption=f"Frame {idx} of {total}", width="stretch",
                   alt="Video frame with boxes drawn by the AI")
        chart.line_chart(pd.DataFrame(history).set_index("frame"), height=180,
                         color=[COLORS["red"], COLORS["teal"], COLORS["blue"]])
        if total:
            progress.progress(min(1.0, (idx + 1) / total))
    progress.empty()
    if not history:
        st.error("The video could not be read.")
        return
    a, b = st.columns(2)
    a.metric("First single frame", f"frame {first_single}" if first_single is not None else "no alert")
    b.metric(f"{needed} frames in a row", f"frame {first_rule}" if first_rule is not None else "no alert")
    st.caption("A clip without fire that alerts on a single frame but not with the rule is a false "
               "alarm the rule prevented. Collect these for your report.")


@st.fragment
def tool() -> None:
    left, right = st.columns([1, 2.05], gap=None)
    with right, st.container(key="detect_view"):
        view = st.empty()
    with left, st.container(key="text_detect"):
        words("<h2>Test the AI on a picture or video</h2>"
              "<p>Choose a sample, or upload your own image or short video.</p>")
        if not model_available():
            st.error("No trained model found. Put your trained weights at **models/best.pt** "
                     "(see scripts/train_colab.py).")
            return
        kind = st.segmented_control("Type", ["Image", "Video"], default="Image", required=True,
                                    key="detect_kind", label_visibility="collapsed")
        with st.popover("Detection settings"):
            conf = st.slider("Show boxes above confidence", 0.05, 0.95, C.DISPLAY_CONF, 0.05)
            threshold = st.slider("Alert threshold", 0.10, 0.95, C.CONF_THRESHOLD, 0.05,
                                  key="detect_threshold")
            needed = st.slider("Frames in a row for an alert (video)", 1, 15, C.ALERT_FRAMES,
                               key="detect_frames")
        if kind == "Image":
            image_tool(view, conf, threshold)
        else:
            video_tool(view, conf, threshold, needed)
        next_link("results", "Scroll for the test results")


def render() -> None:
    tool()
