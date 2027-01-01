"""Section 5: how good the model is, with every chart explained."""
import html
import json

import pandas as pd
import streamlit as st

from core import config as C
from core.charts import CHARTS
from core.nav import next_link
from core.theme import COLORS, words

METRICS = [("recall", "Recall", "Recall, the share of real fire and smoke found"),
           ("precision", "Precision", "Precision, the share of detections that are right"),
           ("mAP50", "mAP@50", "mAP@50, the overall detection score"),
           ("mAP50_95", "mAP@50-95", "mAP@50-95, the same with stricter box placement")]
PLOTS = C.RESULTS_DIR / "plots"


def all_charts() -> list[dict]:
    """Charts with an explanation first, then any other picture in results/plots."""
    known = [c for c in CHARTS if (PLOTS / c["file"]).exists()]
    names = {c["file"] for c in known}
    extra = [{"file": p.name, "name": p.stem.replace("_", " ")}
             for p in sorted(PLOTS.glob("*.png")) if p.name not in names]
    return known + extra


@st.cache_data(show_spinner=False)
def thumbnail(path: str, changed: float):
    import cv2
    img = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB)
    scale = 420 / img.shape[1]
    return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)


def step(by: int, count: int) -> None:
    st.session_state.chart = (st.session_state.chart + by) % count


@st.dialog("Model chart", width="large")
def show_chart() -> None:
    charts = all_charts()
    chart = charts[st.session_state.chart]
    picture, text = st.columns([1.6, 1], gap="medium")
    with picture, st.container(key="big_chart"):
        st.image(str(PLOTS / chart["file"]), width="stretch", alt=chart["name"])
    with text:
        words(f"<h3>{html.escape(chart['name'])}</h3>")
        if "shows" in chart:
            words(f'<p class="label">What it is for</p><p>{html.escape(chart["purpose"])}</p>')
            words(f'<p class="label">How to read it</p><p>{html.escape(chart["reading"])}</p>')
            words('<div class="sw-shows"><p style="font-weight:600">What our model shows</p>'
                  f'<p>{html.escape(chart["shows"])}</p></div>')
        with st.container(horizontal=True):
            st.button("Previous", on_click=step, args=(-1, len(charts)))
            st.button("Next", on_click=step, args=(1, len(charts)))


def open_chart(i: int) -> None:
    st.session_state.chart = i


def bars(per_class: dict) -> str:
    colours = {"fire": COLORS["red"], "smoke": COLORS["teal"]}
    out = ""
    for key, short, _ in METRICS:
        rows = "".join(
            f'<i style="width:{v.get(key, 0) * 100:.1f}%;background:{colours.get(name, COLORS["muted"])}">'
            f"<span>{html.escape(name.capitalize())}</span><span>{v.get(key, 0):.3f}</span></i>"
            for name, v in per_class.items())
        out += f"<div><b>{short}</b>{rows}</div>"
    return f'<div class="sw-bars">{out}</div>'


def alert_rule() -> None:
    """Shown once scripts/eval_alert_rule.py has been run."""
    ev = pd.read_csv(C.RESULTS_DIR / "alert_rule_eval.csv")
    words("<h3>Alert rule compared with single-frame alerts</h3>")
    if {"has_fire", "single_frame_alert", "rule_alert"} <= set(ev.columns):
        no_fire, fire = ev[ev["has_fire"] == 0], ev[ev["has_fire"] == 1]
        a, b = st.columns(2)
        a.metric("False alarms, single frame", int(no_fire["single_frame_alert"].sum()))
        b.metric("False alarms, our rule", int(no_fire["rule_alert"].sum()))
        a.metric("Fires caught, single frame", f"{int(fire['single_frame_alert'].sum())}/{len(fire)}")
        b.metric("Fires caught, our rule", f"{int(fire['rule_alert'].sum())}/{len(fire)}")
    st.dataframe(ev, hide_index=True, width="stretch", height=220)


@st.fragment
def chart_panel(per_class: dict | None) -> None:
    charts = all_charts()
    views = (["Fire and smoke"] if per_class else []) + ([f"All {len(charts)} charts"] if charts else [])
    if (C.RESULTS_DIR / "alert_rule_eval.csv").exists():
        views.append("Alert rule")
    if not views:
        return
    view = st.segmented_control("View", views, default=views[0], required=True, key="results_view",
                                label_visibility="collapsed")
    if view == "Fire and smoke":
        classes = {k: v.get("recall", 0) for k, v in per_class.items()}
        if classes.get("smoke", 0) > classes.get("fire", 1):
            words("<h3>Smoke is easier to find than fire</h3>")
        st.html(bars(per_class))
    elif view == "Alert rule":
        alert_rule()
    else:
        with st.container(key="charts"):
            for start in range(0, len(charts), 3):
                for col, i in zip(st.columns(3, gap="small"), range(start, min(start + 3, len(charts)))):
                    path = PLOTS / charts[i]["file"]
                    with col, st.container(key=f"chart_{i}"):
                        st.image(thumbnail(str(path), path.stat().st_mtime), width="stretch", alt="")
                        clicked = st.button(charts[i]["name"], key=f"open_{i}", on_click=open_chart,
                                            args=(i,), help=charts[i].get("asks"))
                    if clicked:
                        show_chart()
        words('<p class="small">Select a chart name to see it large, with its meaning.</p>')


def render() -> None:
    path = C.RESULTS_DIR / "metrics.json"
    if not path.exists():
        with st.container(key="text_results"):
            words("<h2>No results yet</h2><p>Run scripts/train_colab.py in Google Colab, then copy the "
                  "results/ folder it creates into this repo.</p>")
            next_link("about", "Scroll for about the project")
        return

    m = json.loads(path.read_text())
    test = m.get("test", {})
    left, right = st.columns([1, 1.1], gap=None)
    with left, st.container(key="text_results"):
        words(f"<h2>The model finds {test.get('recall', 0):.0%} of fire and smoke</h2>"
              f"<p>On {m.get('test_images', 0):,} D-Fire test images it had not seen in training, at the "
              "confidence that gives its best balance.</p>")
        words('<dl class="pair">' + "".join(
            f'<div><dd class="big">{test.get(key, 0):.3f}</dd><dt>{text}</dt></div>'
            for key, _, text in METRICS) + "</dl>")
        words(f'<p class="small">Model {html.escape(str(m.get("model", "?")))}, trained for '
              f'{m.get("epochs", "?")} epochs at {m.get("imgsz", "?")} px.</p>')
        false_alarms = sum("false alarm" in e["event"].lower() for e in st.session_state.log)
        if false_alarms:
            words(f'<p class="small">False alarms marked by the operator in this session: {false_alarms}</p>')
        next_link("about", "Scroll for about the project")
    with right, st.container(key="text_results_charts"):
        chart_panel(m.get("per_class"))
