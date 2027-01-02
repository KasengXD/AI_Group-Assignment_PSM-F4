"""
Colours and styling for the whole app.

Each colour has one job: navy for the first and last section, white and a pale
blue-grey in between, UMPSA blue for buttons and links, deep red only for fire,
teal for smoke, yellow as a small highlight.
"""
import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

COLORS = {
    "blue": "#1A478F",      # UMPSA logo blue (buttons, links)
    "navy": "#0F1E3D",      # dark sections and body text
    "teal": "#007C7D",      # smoke (the logo teal, darkened so white text is readable)
    "yellow": "#FDD301",    # UMPSA logo yellow (highlight)
    "tint": "#EEF2F8",      # soft background
    "line": "#D5DDE9",
    "muted": "#4A5468",
    "red": "#8E1B2D",       # fire confirmed
    "wine": "#5B1D2C",      # possible fire, waiting for a person
    "map_green": "#2E7D32", # map marker: camera normal
    "map_red": "#C62828",   # map marker: fire
    "map_grey": "#5B6475",  # map marker: false alarm
}

_MAIN = '[data-testid="stMain"]'
_ROW = '> [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]'
_SPLIT = f'[class*="st-key-sec_"] {_ROW}'

_CSS = f"""
<style>
/* ---- one long page that snaps from section to section */
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] {{ display: none; }}
{_MAIN} {{ scroll-snap-type: y mandatory; }}
[data-testid="stMainBlockContainer"] {{ padding: 0 0 0 88px !important; max-width: none !important; }}
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] {{ gap: 0; }}
[class*="st-key-sec_"] {{ min-height: 100vh; scroll-snap-align: start; gap: 0; transition: background-color .6s; }}
[class*="st-key-sec_"] > [data-testid="stLayoutWrapper"] {{ flex: 1 1 auto; }}
{_SPLIT} {{ gap: 0; min-height: 100vh; align-items: stretch; flex-wrap: nowrap; }}
{_SPLIT} > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] {{ height: 100%; }}
[class*="st-key-text_"] {{ padding: 32px 44px 24px; min-height: 100vh; gap: 14px; flex: 1 1 auto; }}
[class*="st-key-text_"] > div:has(.sw-next), [class*="st-key-text_"] > div:has(.sw-foot) {{ margin-top: auto; }}
.st-key-sec_respond, .st-key-text_results_charts {{ background: {COLORS['tint']}; }}
.st-key-text_respond_call {{ background: #FFFFFF; }}
.st-key-sec_about {{ background: {COLORS['navy']}; }}

/* ---- words */
.sw {{ color: {COLORS['navy']}; font-size: 16px; line-height: 1.5; }}
.sw h1, .sw h2, .sw h3, .sw p, .sw ul, .sw ol, .sw dl, .sw dd {{ margin: 0; padding: 0; }}
.sw h1, .sw h2, .sw h3, .sw .big {{ font-weight: 600; line-height: 1.1; letter-spacing: -.02em; text-wrap: balance; }}
.sw h1 {{ font-size: clamp(36px, 4vw, 60px); }}
.sw h2 {{ font-size: clamp(30px, 2.9vw, 42px); }}
.sw h3 {{ font-size: 20px; }}
.sw h1 + p, .sw h2 + p {{ margin-top: 10px; }}
.sw .lead {{ font-size: 18px; max-width: 46em; }}
.sw .small {{ font-size: 15px; color: {COLORS['muted']}; }}
.sw .pair {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px 24px; }}
.sw .big {{ font-size: 42px; color: {COLORS['blue']}; }}
.sw.dark, .sw.dark h1, .sw.dark h2, .sw.dark h3 {{ color: #FFFFFF; }}
.sw.dark .small {{ color: #D6DEEE; }}
a.sw-next {{ display: inline-flex; align-items: center; gap: 10px; min-height: 44px; font-weight: 600;
  color: {COLORS['blue']}; text-decoration: none; }}
a.sw-next span {{ font-size: 22px; }}
.st-key-sec_watch a.sw-next {{ color: #FFFFFF; }}

/* ---- Watch */
.st-key-sec_watch [data-testid="stWidgetLabel"] p, .st-key-sec_watch [data-testid="stCaptionContainer"] p {{ color: #FFFFFF; }}
.st-key-sec_watch [data-testid="stCaptionContainer"] {{ opacity: 1; }}
.st-key-camera button, [class*="st-key-source_"] button {{ background: transparent !important; color: #FFFFFF !important; border: 1px solid rgba(255,255,255,.5) !important; min-height: 42px; }}
.st-key-camera button[aria-checked="true"], [class*="st-key-source_"] button[aria-checked="true"] {{ background: #FFFFFF !important; color: {COLORS['navy']} !important; border-color: #FFFFFF !important; }}
.st-key-camera button p, [class*="st-key-source_"] button p {{ font-weight: 600; color: inherit !important; }}
.st-key-camera button:disabled:not([aria-checked="true"]), .st-key-watch_buttons button:disabled, [class*="st-key-source_"] button:disabled:not([aria-checked="true"]) {{ opacity: .6; color: #FFFFFF !important; }}
.st-key-watch_buttons button:disabled * {{ color: #FFFFFF !important; }}
.st-key-watch_buttons button {{ min-height: 46px; padding: 0 20px; background: transparent; color: #FFFFFF; border: 2px solid rgba(255,255,255,.6); }}
.st-key-watch_buttons button:hover {{ border-color: #FFFFFF; color: #FFFFFF; }}
.st-key-watch_buttons button p {{ font-weight: 600; }}
.st-key-start button {{ background: {COLORS['yellow']}; color: {COLORS['navy']}; border-color: {COLORS['yellow']}; }}
.st-key-start button:hover {{ background: #FFE14D; color: {COLORS['navy']}; }}
.st-key-start button:disabled {{ background: #5B6881; border-color: #5B6881; color: #FFFFFF; }}
.st-key-confirm button {{ background: #FFFFFF; color: {COLORS['red']}; border-color: #FFFFFF; }}
.st-key-confirm button:hover {{ background: #F7E9EB; color: {COLORS['red']}; }}
.sw-tiles {{ container-type: inline-size; display: grid; gap: 8px; width: 100%; max-width: 560px; color: #FFFFFF; }}
.sw-tiles .head {{ display: flex; justify-content: space-between; font-weight: 600; }}
.sw-tiles .row {{ display: grid; grid-template-columns: repeat(var(--all), minmax(0, 1fr)); gap: 8px; }}
.sw-tiles .row.many {{ gap: 4px; }}
.sw-tiles .tile {{ min-width: 0; height: clamp(64px, 12vh, 130px); border-radius: 8px; overflow: hidden;
  background: rgba(255,255,255,.14); display: flex; align-items: flex-end; position: relative; }}
.sw-tiles .tile i {{ width: 100%; background: {COLORS['yellow']}; }}
.sw-tiles .tile b {{ position: absolute; left: 6px; bottom: 4px; font-size: 14px; font-weight: 600; color: {COLORS['navy']}; }}
.sw-tiles .many .tile b {{ left: 0; right: 0; text-align: center; font-size: 13px; }}
@container (max-width: 520px) {{ .sw-tiles .many {{ grid-template-columns: repeat(var(--half), minmax(0, 1fr)); }} .sw-tiles .many .tile {{ height: 56px; }} }}
.st-key-feed {{ background: #060D1F; min-height: 100vh; height: 100%; position: relative; }}
.st-key-feed [data-testid="stImage"], .st-key-feed [data-testid="stImageContainer"], .st-key-feed [data-testid="stFullScreenFrame"] > div {{ width: 100%; }}
.st-key-feed img {{ width: 100% !important; height: 100vh; object-fit: contain; border-radius: 0; }}
.st-key-feed [data-testid="stImageCaption"] {{ position: absolute; right: 12px; bottom: 12px; padding: 4px 12px;
  border-radius: 8px; background: rgba(6,13,31,.85); color: #FFFFFF; width: fit-content !important; }}
.st-key-feed [data-testid="stImageCaption"] * {{ width: auto !important; color: #FFFFFF; font-size: 15px; font-weight: 600; }}
.sw-nofeed {{ height: 100vh; display: grid; place-content: center; padding: 32px; text-align: center; color: #D6DEEE; }}

/* ---- Map */
.st-key-map_box, .st-key-map_box iframe {{ min-height: 100vh; }}
.st-key-map_box iframe {{ height: 100vh !important; border: 0; display: block; }}
.sw-legend {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px 14px; font-size: 15px; }}
.sw-legend span {{ display: flex; align-items: center; gap: 8px; }}
.sw-legend i {{ flex: none; width: 14px; height: 14px; border-radius: 50%; }}
.sw-legend i.pin {{ border-radius: 50% 50% 50% 0; transform: rotate(-45deg); }}
.sw-legend i.line {{ width: 22px; height: 0; border-radius: 0; }}

/* ---- Respond */
.sw .tel {{ display: block; font-weight: 600; letter-spacing: -.02em; line-height: 1.15; color: {COLORS['blue']}; text-decoration: none; white-space: nowrap; }}
.sw dl.calls > div {{ display: flex; flex-wrap: wrap; justify-content: space-between; gap: 0 12px; padding: 7px 0; border-bottom: 1px solid {COLORS['line']}; }}
.sw dl.calls dd {{ text-align: right; }}
.sw dl.calls a {{ color: {COLORS['blue']}; font-weight: 600; text-decoration: none; white-space: nowrap; }}
.st-key-message textarea {{ background: #FFFFFF; }}

/* ---- Detect */
.st-key-detect_view {{ background: {COLORS['navy']}; min-height: 100vh; height: 100%; justify-content: center; }}
.st-key-detect_view img {{ width: 100% !important; max-height: 100vh; object-fit: contain; border-radius: 0; }}
.st-key-detect_view [data-testid="stImage"] {{ width: 100%; }}
.st-key-detect_view [data-testid="stImageCaption"] {{ color: #FFFFFF; padding-bottom: 8px; }}

/* ---- Results */
.sw-bars {{ display: grid; gap: 16px; }}
.sw-bars b {{ font-weight: 600; }}
.sw-bars i {{ display: flex; justify-content: space-between; margin-top: 4px; padding: 4px 12px; border-radius: 6px;
  color: #FFFFFF; font-style: normal; font-weight: 600; font-size: 15px; min-width: 112px; }}
.st-key-charts [data-testid="stVerticalBlockBorderWrapper"], [class*="st-key-chart_"] {{ background: #FFFFFF; border-radius: 10px; padding: 8px; gap: 4px; }}
[class*="st-key-chart_"] img {{ height: clamp(56px, 11vh, 130px); object-fit: contain; width: 100% !important; }}
[class*="st-key-chart_"] button {{ min-height: 36px; justify-content: flex-start; padding: 0; text-align: left; border: 0; background: transparent; color: {COLORS['blue']}; }}
[class*="st-key-chart_"] button p {{ font-weight: 600; font-size: 14px; line-height: 1.2; white-space: normal; }}
.st-key-big_chart img {{ height: min(64vh, 620px); object-fit: contain; }}
@media (max-width: 760px) {{ .st-key-big_chart img {{ height: auto; }} }}
.sw-shows {{ background: {COLORS['blue']}; color: #FFFFFF; border-radius: 12px; padding: 14px 16px; }}
.sw .label {{ font-weight: 600; color: {COLORS['blue']}; }}

/* ---- About */
.sw-steps {{ list-style: none; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 240px), 1fr)); gap: 20px 28px; }}
.sw-steps li {{ border-top: 2px solid {COLORS['yellow']}; padding-top: 12px; margin: 0; }}
.st-key-setup_status button {{ min-height: 46px; }}

/* ---- phones and narrow windows */
@media (max-width: 860px) {{
  {_MAIN} {{ scroll-snap-type: y proximity; }}
  [data-testid="stMainBlockContainer"] {{ padding: 0 0 66px 0 !important; }}
  [class*="st-key-sec_"], {_SPLIT} {{ min-height: 0; }}
  {_SPLIT} {{ flex-direction: column; }}
  {_SPLIT} > [data-testid="stColumn"] {{ width: 100% !important; min-width: 100% !important; flex: none !important; }}
  [class*="st-key-text_"] {{ padding: 28px 20px; min-height: 0; }}
  .st-key-sec_watch {_ROW} > [data-testid="stColumn"]:last-child {{ order: -1; }}
  .st-key-feed, .st-key-detect_view {{ min-height: 0; }}
  .st-key-feed img, .sw-nofeed {{ height: 340px; }}
  .st-key-map_box, .st-key-map_box iframe {{ min-height: 0; height: 420px !important; }}
}}
@media (max-height: 700px) and (min-width: 861px) {{ [class*="st-key-text_"] {{ padding-top: 22px; padding-bottom: 12px; gap: 10px; }} .sw h1 {{ font-size: 42px; }} .sw h2 {{ font-size: 34px; }} }}
@media (prefers-reduced-motion: reduce) {{ [class*="st-key-sec_"] {{ transition: none; }} }}
</style>
"""


def inject_css() -> None:
    st.html(_CSS)


@lru_cache(maxsize=4)
def data_uri(path: Path) -> str | None:
    """A small PNG as text, so it can sit inside HTML."""
    if not path.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode()


def words(html: str, dark: bool = False) -> None:
    """Show a block of HTML in the app's text style."""
    st.html(f'<div class="sw{" dark" if dark else ""}">{html}</div>')


DISCLAIMER = (
    "Disclaimer: the videos and images in this demo come from public datasets, staged fire drills "
    "and online sample clips. They are not real UMPSA CCTV footage and do not represent actual "
    "incidents or conditions at UMPSA. Camera positions, routes and assembly points are for "
    "demonstration only and are not official UMPSA plans."
)
