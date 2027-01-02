"""
Fire & smoke detection with a trained Ultralytics YOLO model, plus the
"N frames in a row" alert rule.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np
import streamlit as st

from core.config import DEMO_IMAGE_DIR, DEMO_VIDEO_DIR, DISPLAY_CONF, IMG_SIZE, MODEL_PATH

IMAGES = (".jpg", ".jpeg", ".png", ".webp")
VIDEOS = (".mp4", ".mov", ".avi", ".mkv")


def model_available(path: Path = MODEL_PATH) -> bool:
    return Path(path).exists()


@st.cache_resource(show_spinner="Loading the fire & smoke model…")
def load_model(path: str = str(MODEL_PATH)):
    from ultralytics import YOLO  # imported here so pages load fast

    return YOLO(path)


def detect_frame(model, frame_bgr: np.ndarray, conf: float = DISPLAY_CONF,
                 imgsz: int = IMG_SIZE) -> tuple[np.ndarray, list[dict]]:
    """Run the model on one BGR frame.

    Returns the frame with boxes drawn (RGB, ready for st.image) and a list of
    detections: {"class", "confidence", "box": [x1, y1, x2, y2]}.
    """
    result = model.predict(frame_bgr, conf=conf, imgsz=imgsz, verbose=False)[0]
    annotated_rgb = result.plot()[:, :, ::-1]  # plot() gives BGR
    detections: list[dict] = []
    boxes = result.boxes
    if boxes is not None and len(boxes):
        for cls_id, score, xyxy in zip(boxes.cls.tolist(), boxes.conf.tolist(),
                                       boxes.xyxy.tolist()):
            detections.append({
                "class": str(result.names[int(cls_id)]).lower(),
                "confidence": round(float(score), 3),
                "box": [int(round(v)) for v in xyxy],
            })
    return np.ascontiguousarray(annotated_rgb), detections


def max_conf(detections: list[dict], cls: str) -> float:
    return max((d["confidence"] for d in detections if d["class"] == cls), default=0.0)


def decode_image(data: bytes) -> np.ndarray | None:
    """Uploaded image bytes -> BGR array (None if the file is not an image)."""
    arr = np.frombuffer(data, dtype=np.uint8)
    return cv2.imdecode(arr, cv2.IMREAD_COLOR)


@st.cache_data(show_spinner=False, max_entries=8)
def read_image(data: bytes) -> np.ndarray | None:
    """Image as BGR, made smaller if it is a large phone photo."""
    img = decode_image(data)
    if img is not None and max(img.shape[:2]) > 1600:
        scale = 1600 / max(img.shape[:2])
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return img


def sample_files(folder: Path, exts: tuple[str, ...]) -> list[Path]:
    if not folder.exists():
        return []
    # very small files are broken copies
    return sorted((p for p in folder.rglob("*")
                   if p.suffix.lower() in exts and p.stat().st_size > 1024), key=lambda p: p.stem.lower())


def camera_files(cam_id: str) -> dict[str, Path]:
    """What a camera can play: {"Video": path, "Picture": path, "Picture 2": path, ...}.

    A file belongs to CAM-01 if its name starts with cam01, in demo_videos/ for
    videos and demo_images/ for pictures. Extra ones are cam01_2, cam01_3, ...
    """
    number = int(re.search(r"\d+", cam_id).group())
    name = re.compile(rf"cam[-_ ]?0*{number}(?!\d)", re.IGNORECASE)
    found = {}
    for kind, folder, exts in (("Video", DEMO_VIDEO_DIR, VIDEOS), ("Picture", DEMO_IMAGE_DIR, IMAGES)):
        files = [p for p in sample_files(folder, exts) if name.match(p.stem)]
        for i, path in enumerate(files, 1):
            found[kind if i == 1 else f"{kind} {i}"] = path
    return found


class AlertRule:
    """Raise an alert only when fire OR smoke is at least `threshold`
    confident in `frames_needed` processed frames in a row.

    One noisy frame (fog, a sunset, a reflection) resets nothing important,
    and a single low-confidence box never triggers an alarm on its own.
    """

    def __init__(self, threshold: float, frames_needed: int):
        self.threshold = threshold
        self.frames_needed = frames_needed
        self.streak = 0

    def update(self, fire_conf: float, smoke_conf: float) -> bool:
        if max(fire_conf, smoke_conf) >= self.threshold:
            self.streak += 1
        else:
            self.streak = 0
        return self.streak >= self.frames_needed

    def reset(self) -> None:
        self.streak = 0


def iter_video(path: str | Path, stride: int) -> Iterator[tuple[int, int, float, np.ndarray]]:
    """Yield (frame_index, total_frames, fps, frame_bgr) for every `stride`-th frame."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    idx = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if idx % stride == 0:
                yield idx, total, fps, frame
            idx += 1
    finally:
        cap.release()
