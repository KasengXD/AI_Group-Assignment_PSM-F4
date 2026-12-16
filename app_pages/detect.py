import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from core import config as C
from core.detector import (AlertRule, decode_image, detect_frame, iter_video, load_model,
                           max_conf, model_available)
from core.theme import COLORS, disclaimer, inject_css, page_header

inject_css()
page_header("Detect", "Test the fire & smoke model on an image or a short video", tag=None)
disclaimer()

if not model_available():
    st.error("No trained model found. Put your trained weights at **models/best.pt** "
             "(see scripts/train_colab.py).")
    st.stop()

with st.sidebar:
    st.header("Settings")
    conf = st.slider("Show boxes above confidence", 0.05, 0.95, C.DISPLAY_CONF, 0.05)
    threshold = st.slider("Alert threshold", 0.10, 0.95, C.CONF_THRESHOLD, 0.05)
    frames_needed = st.slider("Frames in a row for an alert", 1, 15, C.ALERT_FRAMES)

model = load_model(str(C.MODEL_PATH))
tab_img, tab_vid = st.tabs(["Image", "Video"])


def sample_files(folder: Path, exts: tuple[str, ...]) -> list[Path]:
    if not folder.exists():
        return []
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in exts)


# ---------------------------------------------------------------- image ----
with tab_img:
    src = st.radio("Image source", ["Upload", "Sample images"], horizontal=True, key="img_src")
    image_bgr, name = None, None
    if src == "Upload":
        up = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png", "webp"])
        if up:
            image_bgr, name = decode_image(up.getvalue()), up.name
    else:
        samples = sample_files(C.DEMO_IMAGE_DIR, (".jpg", ".jpeg", ".png", ".webp"))
        if not samples:
            st.info("Add a few images to the demo_images/ folder (D-Fire test images, "
                    "UMPSA trial photos).")
        else:
            pick = st.selectbox("Sample image", samples,
                                format_func=lambda p: str(p.relative_to(C.DEMO_IMAGE_DIR)))
            image_bgr, name = decode_image(pick.read_bytes()), pick.name

    if image_bgr is None and name:
        st.error("That file could not be read as an image.")
    elif image_bgr is not None:
        annotated, dets = detect_frame(model, image_bgr, conf=conf)
        c1, c2 = st.columns(2)
        c1.image(image_bgr[:, :, ::-1], caption=f"Original · {name}", width="stretch")
        c2.image(annotated, caption="Detections", width="stretch")

        fire, smoke = max_conf(dets, "fire"), max_conf(dets, "smoke")
        if max(fire, smoke) >= threshold:
            st.error(f"Fire or smoke detected · fire {fire:.2f} · smoke {smoke:.2f}")
        elif dets:
            st.warning(f"Low-confidence detection only (below {threshold:.2f}) · "
                       f"fire {fire:.2f} · smoke {smoke:.2f}")
        else:
            st.success("No fire or smoke detected")
        if dets:
            st.dataframe(pd.DataFrame(dets), hide_index=True, width="stretch")

# ---------------------------------------------------------------- video ----
with tab_vid:
    src_v = st.radio("Video source", ["Upload", "Sample videos"], horizontal=True, key="vid_src")
    video_path = None
    if src_v == "Upload":
        upv = st.file_uploader("Upload a short video (10–30 s works best)",
                               type=["mp4", "mov", "avi", "mkv"])
        if upv:
            tmp = tempfile.NamedTemporaryFile(delete=False, suffix=Path(upv.name).suffix)
            tmp.write(upv.getvalue())
            tmp.close()
            video_path = tmp.name
    else:
        vids = sample_files(C.DEMO_VIDEO_DIR, (".mp4", ".mov", ".avi", ".mkv"))
        if not vids:
            st.info("Add short D-Fire clips to the demo_videos/ folder.")
        else:
            video_path = str(st.selectbox("Sample video", vids, format_func=lambda p: p.name))

    stride = st.slider("Process every Nth frame", 1, 10, C.FRAME_STRIDE)
    run = st.button("Run detection", type="primary", disabled=video_path is None)

    if run and video_path:
        frame_ph, chart_ph, info_ph = st.empty(), st.empty(), st.empty()
        rule = AlertRule(threshold, frames_needed)
        history, first_single, first_rule = [], None, None
        progress = st.progress(0.0)
        for idx, total, fps, frame in iter_video(video_path, stride):
            annotated, dets = detect_frame(model, frame, conf=min(conf, threshold))
            fire, smoke = max_conf(dets, "fire"), max_conf(dets, "smoke")
            history.append({"frame": idx, "fire": fire, "smoke": smoke, "threshold": threshold})
            if first_single is None and max(fire, smoke) >= threshold:
                first_single = idx
            if rule.update(fire, smoke) and first_rule is None:
                first_rule = idx
            frame_ph.image(annotated, caption=f"Frame {idx} / {total}", width="stretch")
            chart_ph.line_chart(pd.DataFrame(history).set_index("frame"), height=200,
                                color=[COLORS["red"], COLORS["grey"], COLORS["blue"]])
            if total:
                progress.progress(min(1.0, (idx + 1) / total))
        progress.empty()

        if not history:
            st.error("The video could not be read.")
        else:
            st.subheader("Single-frame alert vs alert rule")
            a, b = st.columns(2)
            a.metric("Single frame above threshold",
                     f"frame {first_single}" if first_single is not None else "no alert")
            b.metric(f"{frames_needed} frames in a row (our rule)",
                     f"frame {first_rule}" if first_rule is not None else "no alert")
            st.caption("A clip without fire that alerts on a single frame but not with the rule "
                       "is a false alarm the rule prevented. Collect these for your report.")
