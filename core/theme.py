"""
UMPSA-inspired colours and small styled components.

UMPSA describes its logo as using blue, cyan, yellow, elephant ivory and white,
but does not publish exact colour codes. The hex values below are
approximations: if you have the official logo file, pick the exact colours
from it with any colour picker and update them here and in
.streamlit/config.toml.
"""
import base64
import html
from functools import lru_cache

import streamlit as st

COLORS = {
    "blue": "#1A478F",      # UMPSA logo blue (buttons, links, headings)
    "navy": "#0F1E3D",      # header bar and body text
    "cyan": "#009FA0",      # UMPSA logo teal (secondary accent)
    "yellow": "#FDD301",    # UMPSA logo yellow (highlight accent)
    "ivory": "#F5F0E6",     # soft background panels
    "white": "#FFFFFF",
    "red": "#C62828",       # fire / alert
    "amber": "#B45309",     # possible fire, awaiting confirmation
    "green": "#2E7D32",     # normal
    "grey": "#5B6475",      # false alarm, muted text
}

_CSS = f"""
<style>
/* keep content below Streamlit's top bar */
.block-container, [data-testid="stMainBlockContainer"], [data-testid="block-container"] {{
  padding-top: 5rem !important; padding-bottom: 2rem !important; }}
.sw-header {{
  background: {COLORS['navy']}; color: {COLORS['white']};
  border-bottom: 5px solid {COLORS['yellow']};
  border-radius: 10px; padding: 14px 20px; margin-bottom: 14px;
  display: flex; align-items: center; gap: 18px;
}}
.sw-logo {{ background: {COLORS['white']}; border-radius: 8px; padding: 6px 10px;
  flex: 0 0 auto; line-height: 0; }}
.sw-logo img {{ height: 72px; width: auto; }}
@media (max-width: 640px) {{ .sw-logo img {{ height: 48px; }} }}
.sw-title {{ color: {COLORS['white']}; font-size: 1.6rem; font-weight: 700;
  line-height: 1.25; margin: 0; padding: 0; }}
.sw-header p {{ color: #D6DEEE; margin: 2px 0 0; font-size: 0.92rem; }}
.sw-tag {{
  display: inline-block; margin-top: 8px; padding: 2px 10px; border-radius: 999px;
  border: 1px solid {COLORS['yellow']}; color: {COLORS['yellow']}; font-size: 0.8rem;
}}
.sw-banner {{ border-radius: 10px; padding: 12px 18px; margin: 4px 0 14px; color: #FFFFFF; }}
.sw-banner b {{ font-size: 1.1rem; letter-spacing: 0.02em; }}
.sw-banner span {{ display: block; font-size: 0.92rem; margin-top: 2px; }}
.sw-card {{
  background: {COLORS['ivory']}; border-radius: 10px; padding: 12px 16px;
  border-left: 0; margin-bottom: 8px;
}}
.sw-disclaimer {{ background: #FFF8E1; border-left: 4px solid {COLORS['yellow']};
  border-radius: 8px; padding: 10px 14px; margin: 0 0 14px; color: {COLORS['navy']};
  font-size: 0.88rem; line-height: 1.45; }}
.sw-pill {{ display: inline-block; padding: 2px 10px; border-radius: 999px;
  font-size: 0.8rem; font-weight: 600; }}
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


@lru_cache(maxsize=1)
def _logo_data_uri() -> str | None:
    from core.config import LOGO_PATH
    if not LOGO_PATH.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode()


def page_header(title: str, subtitle: str, tag: str | None = "Simulated CCTV feeds") -> None:
    tag_html = f'<div class="sw-tag">{html.escape(tag)}</div>' if tag else ""
    logo = _logo_data_uri()
    logo_html = (f'<div class="sw-logo"><img src="{logo}" alt="UMPSA logo"></div>'
                 if logo else "")
    st.markdown(
        f'<div class="sw-header">{logo_html}<div>'
        f'<div class="sw-title">{html.escape(title)}</div>'
        f"<p>{html.escape(subtitle)}</p>{tag_html}</div></div>",
        unsafe_allow_html=True,
    )


DISCLAIMER = (
    "<b>Disclaimer:</b> The videos and images in this demo come from public datasets, "
    "staged fire drills and online sample clips. They are not real UMPSA CCTV footage and "
    "do not represent actual incidents or conditions at UMPSA. Camera positions, routes "
    "and assembly points are for demonstration only and are not official UMPSA plans."
)


def disclaimer() -> None:
    st.markdown(f'<div class="sw-disclaimer">{DISCLAIMER}</div>', unsafe_allow_html=True)


def banner(kind: str, title: str, text: str) -> None:
    """kind: 'pending' | 'confirmed' | 'false' | 'ok'"""
    bg = {
        "pending": COLORS["amber"],
        "confirmed": COLORS["red"],
        "false": COLORS["grey"],
        "ok": COLORS["green"],
    }[kind]
    st.markdown(
        f'<div class="sw-banner" style="background:{bg}" role="alert">'
        f"<b>{html.escape(title)}</b><span>{html.escape(text)}</span></div>",
        unsafe_allow_html=True,
    )


def pill(text: str, kind: str) -> str:
    styles = {
        "ok": ("#DCFCE7", "#14532D"),
        "alert": ("#FEE2E2", "#991B1B"),
        "pending": ("#FEF3C7", "#78350F"),
        "muted": ("#E5E7EB", "#374151"),
    }
    bg, fg = styles[kind]
    return f'<span class="sw-pill" style="background:{bg};color:{fg}">{html.escape(text)}</span>'


def show_logo() -> None:
    from core.config import LOGO_PATH

    if LOGO_PATH.exists():
        # Top-left corner: "ASAPWatch" with the UMPSA emblem (emblem only when the
        # sidebar is collapsed). The full UMPSA logo is in each page header.
        brand = LOGO_PATH.with_name("asapwatch_logo.png")
        emblem = LOGO_PATH.with_name("umpsa_emblem.png")
        st.logo(str(brand if brand.exists() else LOGO_PATH), size="large",
                icon_image=str(emblem) if emblem.exists() else None)
