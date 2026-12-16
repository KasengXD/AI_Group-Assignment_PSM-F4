import json

import pandas as pd
import streamlit as st

from core import config as C
from core.theme import inject_css, page_header

inject_css()
page_header("Model Performance", "Results of the trained model on the D-Fire test set", tag=None)

metrics_path = C.RESULTS_DIR / "metrics.json"
if not metrics_path.exists():
    st.info("No results yet. Run scripts/train_colab.py in Google Colab, then copy the "
            "results/ folder it creates into this repo.")
    st.stop()

m = json.loads(metrics_path.read_text())
test = m.get("test", {})

st.subheader("Overall (test set)")
c1, c2, c3, c4 = st.columns(4)
c1.metric("mAP@50", f"{test.get('mAP50', 0):.3f}")
c2.metric("mAP@50-95", f"{test.get('mAP50_95', 0):.3f}")
c3.metric("Precision", f"{test.get('precision', 0):.3f}")
c4.metric("Recall", f"{test.get('recall', 0):.3f}")
st.caption(f"Model: {m.get('model', '?')} · epochs: {m.get('epochs', '?')} · "
           f"image size: {m.get('imgsz', '?')} · test images: {m.get('test_images', '?')}")

per_class = m.get("per_class")
if per_class:
    st.subheader("Per class")
    df = pd.DataFrame(per_class).T.rename_axis("class").reset_index()
    st.dataframe(df.round(3), hide_index=True, width="stretch")

plots_dir = C.RESULTS_DIR / "plots"
if plots_dir.exists():
    preferred = ["confusion_matrix_normalized.png", "confusion_matrix.png",
                 "BoxPR_curve.png", "PR_curve.png", "BoxF1_curve.png", "F1_curve.png",
                 "results.png"]
    plots = [plots_dir / p for p in preferred if (plots_dir / p).exists()]
    plots += [p for p in sorted(plots_dir.glob("*.png")) if p not in plots]
    if plots:
        st.subheader("Charts")
        cols = st.columns(2)
        for i, p in enumerate(plots):
            cols[i % 2].image(str(p), caption=p.stem.replace("_", " "), width="stretch")

rule_path = C.RESULTS_DIR / "alert_rule_eval.csv"
if rule_path.exists():
    st.subheader("Alert rule vs single-frame alerts")
    ev = pd.read_csv(rule_path)
    st.dataframe(ev, hide_index=True, width="stretch")
    if {"has_fire", "single_frame_alert", "rule_alert"} <= set(ev.columns):
        no_fire = ev[ev["has_fire"] == 0]
        fire = ev[ev["has_fire"] == 1]
        a, b, c, d = st.columns(4)
        a.metric("False alarms · single frame", int(no_fire["single_frame_alert"].sum()))
        b.metric("False alarms · our rule", int(no_fire["rule_alert"].sum()))
        c.metric("Fires caught · single frame", f"{int(fire['single_frame_alert'].sum())}/{len(fire)}")
        d.metric("Fires caught · our rule", f"{int(fire['rule_alert'].sum())}/{len(fire)}")

if st.session_state.get("log"):
    false_alarms = sum("false alarm" in e["event"].lower() for e in st.session_state.log)
    st.caption(f"False alarms marked by the operator in this session: {false_alarms}")
