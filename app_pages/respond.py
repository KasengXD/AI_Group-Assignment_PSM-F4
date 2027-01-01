"""Section 3: who to call, the evacuation message and the alert log."""
import html

import streamlit as st

from app_pages.campus_map import minutes
from app_pages.watch import camera_by_id
from core import config as C
from core.nav import next_link
from core.notify import send_message, telegram_configured
from core.state import add_log, log_frame
from core.theme import COLORS, words


def send_evacuation():
    inc = st.session_state.incident
    ok, note = send_message(st.session_state[message_key(inc)])
    if ok:
        st.session_state.message_sent = True
    add_log(inc["camera_id"], f"Evacuation message: {note}")


def message_key(inc: dict) -> str:
    return f"msg_{inc['camera_id']}_{inc['time']}"


def tel(number: str, style: str = "") -> str:
    digits = "".join(ch for ch in number if ch.isdigit())
    return f'<a class="tel" style="{style}" href="tel:{digits}">{html.escape(number)}</a>'


def calls(camera: dict) -> str:
    rows = [(C.COLLEGE_OFFICES[code]["name"], C.COLLEGE_OFFICES[code]["numbers"])
            for code in camera.get("colleges", [])]
    rows += [(c["name"], [c["number"]]) for c in C.CONTACTS if c["number"] != "999"]
    return '<dl class="calls">' + "".join(
        f"<div><dt>{html.escape(name)}</dt><dd>{''.join(tel(n) for n in numbers)}</dd></div>"
        for name, numbers in rows) + "</dl>"


def render() -> None:
    inc = st.session_state.incident
    confirmed = bool(inc) and inc["status"] == "confirmed"
    first, second, third = st.columns([1, 1.05, 1.15], gap=None)

    with first, st.container(key="text_respond_call"):
        line = C.EMERGENCY_LINE
        words("<h2>Call first</h2>")
        words(f"<p style='font-weight:600'>{html.escape(line['name'])}</p>{tel(line['number'], 'font-size:40px')}")
        words("<p style='font-weight:600'>Bomba (emergency)</p>"
              + tel("999", f"font-size:92px;color:{COLORS['red']}"))
        next_link("detect", "Scroll to test the AI")

    with second, st.container(key="text_respond_numbers"):
        camera = camera_by_id(inc["camera_id"] if inc else st.session_state.camera)
        words("<h3>Other numbers</h3>" + calls(camera))

    with third, st.container(key="text_respond_message"):
        words("<h3>Evacuation message</h3>")
        if confirmed:
            e = inc["evac"]
            default = C.EVAC_TEMPLATE.format(location=inc["camera_name"], assembly=e["assembly_point"],
                                             minutes=minutes(e))
            with st.container(key="message"):
                st.text_area("Message to residents", value=default, height=190, key=message_key(inc),
                             label_visibility="collapsed")
            sent = st.session_state.message_sent
            st.button("Sent" if sent else "Send to residents", on_click=send_evacuation,
                      type="primary", width="stretch", disabled=sent)
            st.caption("Sends to the Telegram test group." if telegram_configured()
                       else "Demo mode: sending is simulated (no Telegram secrets set).")
        else:
            words('<p class="small">The message is filled in for you after a fire is confirmed '
                  "in the Watch section.</p>")
        words("<h3>Alert log</h3>")
        log = log_frame()
        if log.empty:
            words('<p class="small">No events yet. Start the simulation in the Watch section.</p>')
        else:
            st.dataframe(log, hide_index=True, width="stretch", height=min(178, 38 + 35 * len(log)))
            st.download_button("Download log (CSV)", log.to_csv(index=False).encode(),
                               "alert_log.csv", "text/csv", on_click="ignore")
