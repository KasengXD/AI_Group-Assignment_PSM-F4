"""
Compare "alert on any single frame" with our "N frames in a row" rule.

1. Collect 10–20 short clips: some with fire/smoke (D-Fire videos) and some
   without (fog, haze, sunsets, steam, normal campus scenes).
2. List them in a CSV, e.g. results/video_labels.csv:
       video,has_fire
       demo_videos/cam03.mp4,1
       clips/fog_morning.mp4,0
3. Run from the repo root:
       python scripts/eval_alert_rule.py --labels results/video_labels.csv

Writes results/alert_rule_eval.csv, which the Model Performance page shows.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.detector import AlertRule, iter_video  # noqa: E402


def max_conf(result, cls_name: str) -> float:
    boxes = result.boxes
    if boxes is None or not len(boxes):
        return 0.0
    vals = [float(s) for c, s in zip(boxes.cls.tolist(), boxes.conf.tolist())
            if str(result.names[int(c)]).lower() == cls_name]
    return max(vals, default=0.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labels", default="results/video_labels.csv")
    ap.add_argument("--model", default="models/best.pt")
    ap.add_argument("--threshold", type=float, default=0.50)
    ap.add_argument("--frames", type=int, default=5)
    ap.add_argument("--stride", type=int, default=4)
    ap.add_argument("--out", default="results/alert_rule_eval.csv")
    args = ap.parse_args()

    from ultralytics import YOLO
    model = YOLO(str(ROOT / args.model))
    labels = pd.read_csv(ROOT / args.labels)

    rows = []
    for _, row in labels.iterrows():
        path = ROOT / row["video"]
        rule = AlertRule(args.threshold, args.frames)
        first_single = first_rule = None
        n = 0
        for idx, _total, _fps, frame in iter_video(path, args.stride):
            r = model.predict(frame, conf=0.10, imgsz=640, verbose=False)[0]
            fire, smoke = max_conf(r, "fire"), max_conf(r, "smoke")
            if first_single is None and max(fire, smoke) >= args.threshold:
                first_single = idx
            if rule.update(fire, smoke) and first_rule is None:
                first_rule = idx
            n += 1
        rows.append({
            "video": row["video"],
            "has_fire": int(row["has_fire"]),
            "frames_checked": n,
            "single_frame_alert": int(first_single is not None),
            "single_frame_at": first_single,
            "rule_alert": int(first_rule is not None),
            "rule_at": first_rule,
        })
        print(rows[-1])

    out = pd.DataFrame(rows)
    (ROOT / args.out).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(ROOT / args.out, index=False)
    no_fire, fire = out[out.has_fire == 0], out[out.has_fire == 1]
    print(f"\nFalse alarms  single frame: {no_fire.single_frame_alert.sum()}  "
          f"rule: {no_fire.rule_alert.sum()}  (of {len(no_fire)} clips without fire)")
    print(f"Fires caught  single frame: {fire.single_frame_alert.sum()}  "
          f"rule: {fire.rule_alert.sum()}  (of {len(fire)} clips with fire)")


if __name__ == "__main__":
    main()
