"""
Send the evacuation message to a TEST Telegram group.

Set these in .streamlit/secrets.toml (locally) or in the Streamlit Cloud
"Secrets" box. Never commit the real token to GitHub.

[telegram]
bot_token = "123456:ABC..."
chat_id = "-1001234567890"

Without secrets the app simulates sending, which is fine for the demo.
"""
from __future__ import annotations

import requests
import streamlit as st


def telegram_configured() -> bool:
    try:
        return bool(st.secrets["telegram"]["bot_token"] and st.secrets["telegram"]["chat_id"])
    except Exception:
        return False


def send_message(text: str) -> tuple[bool, str]:
    if not telegram_configured():
        return True, "Simulated send (no Telegram secrets set)"
    token = st.secrets["telegram"]["bot_token"]
    chat_id = st.secrets["telegram"]["chat_id"]
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat_id, "text": text}, timeout=10)
        if r.ok:
            return True, "Sent to the Telegram test group"
        return False, f"Telegram error {r.status_code}"
    except requests.RequestException as e:
        return False, f"Could not reach Telegram: {e.__class__.__name__}"
