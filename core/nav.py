"""The icon strip on the left, and scrolling between sections."""
from __future__ import annotations

import streamlit as st

from core.config import LOGO_PATH
from core.theme import data_uri

# (section name, label, icon drawing)
SECTIONS = [
    ("watch", "Watch", "M12 3l8 3v6c0 4.5-3.2 7.8-8 9-4.8-1.2-8-4.5-8-9V6z"),
    ("map", "Map", "M9 4L3 6.5v13.5l6-2.5 6 2.5 6-2.5V4l-6 2.5zM9 4v13.5M15 6.5V20"),
    ("respond", "Respond", "M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 "
                           "0 0 1 2-2"),
    ("detect", "Detect", "M10.5 4a6.5 6.5 0 1 0 0 13 6.5 6.5 0 0 0 0-13M15.5 15.5L21 21"),
    ("results", "Results", "M4 20V11M10 20V5M16 20v-7M21 20H3"),
    ("about", "About", "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M12 11v5M12 7.5v.1"),
]

_CSS = """
nav { position: fixed; left: 0; top: 0; bottom: 0; width: 88px; z-index: 99; box-sizing: border-box;
  padding: 16px 8px; background: #FFFFFF; border-right: 1px solid #D5DDE9; display: flex;
  flex-direction: column; align-items: center; gap: 6px; }
img { height: 56px; width: auto; margin-bottom: 14px; }
button { width: 72px; min-height: 58px; padding: 7px 2px; border: 0; border-radius: 12px; cursor: pointer;
  background: transparent; color: #4A5468; font: 600 13px/1.3 Figtree, system-ui, sans-serif;
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px;
  transition: background-color .25s, color .25s; }
button:hover { background: #EEF2F8; }
button[aria-current=page] { background: #1A478F; color: #FFFFFF; }
button:focus-visible { outline: 3px solid #FDD301; outline-offset: 2px; }
@media (max-width: 860px) {
  nav { top: auto; right: 0; width: auto; height: 66px; flex-direction: row; gap: 2px; padding: 4px;
    border-right: 0; border-top: 1px solid #D5DDE9; }
  img { display: none; }
  button { flex: 1; width: auto; min-width: 0; }
}
"""

_JS = """
const section = (name) => document.querySelector('.st-key-sec_' + name);
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const go = (name) => section(name)?.scrollIntoView({ behavior: calm() ? 'auto' : 'smooth', block: 'start' });

export default function ({ parentElement, data }) {
  const page = document.querySelector('[data-testid="stMain"]');
  const buttons = [...parentElement.querySelectorAll('button')];
  buttons.forEach((b) => { b.onclick = () => go(b.dataset.name); });

  // Mark the section in the middle of the screen
  const mark = () => {
    let current = buttons[0];
    buttons.forEach((b) => {
      const s = section(b.dataset.name);
      if (s && s.getBoundingClientRect().top < innerHeight / 2) current = b;
    });
    buttons.forEach((b) => (b === current ? b.setAttribute('aria-current', 'page') : b.removeAttribute('aria-current')));
  };
  page.addEventListener('scroll', mark, { passive: true });
  mark();

  // "Scroll for ..." links carry a class such as goto-map
  const follow = (e) => {
    const link = e.target.closest?.('a[class*="goto-"]');
    if (!link) return;
    e.preventDefault();
    go(link.className.match(/goto-(\\w+)/)[1]);
  };
  document.addEventListener('click', follow);

  // Python can ask for a scroll, once per request number
  if (data.request && window.asapwatchScroll !== data.request) {
    window.asapwatchScroll = data.request;
    setTimeout(() => go(data.target), 700);
  }
  return () => { page.removeEventListener('scroll', mark); document.removeEventListener('click', follow); };
}
"""


def _html() -> str:
    emblem = data_uri(LOGO_PATH.with_name("umpsa_emblem.png"))
    logo = f'<img src="{emblem}" alt="UMPSA emblem">' if emblem else ""
    return f'<nav aria-label="Sections">{logo}' + "".join(
        f'<button type="button" data-name="{name}"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
        'stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true"><path d="{icon}"></path></svg><span>{label}</span></button>'
        for name, label, icon in SECTIONS) + "</nav>"


_strip = st.components.v2.component("asapwatch_icon_strip", html=_html(), css=_CSS, js=_JS)


def icon_strip() -> None:
    request = st.session_state.get("scroll_request") or {}
    _strip(key="icon_strip", data={"target": request.get("target"), "request": request.get("id")})


def scroll_to(name: str) -> None:
    """Scroll the browser to a section on the next run."""
    import uuid
    st.session_state.scroll_request = {"target": name, "id": uuid.uuid4().hex}


def next_link(name: str, text: str) -> None:
    """The "Scroll for ..." link at the bottom of a section."""
    st.html(f'<a class="sw-next goto-{name}" href="#{name}"><span aria-hidden="true">↓</span> {text}</a>')
