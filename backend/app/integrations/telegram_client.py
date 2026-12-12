"""Send messages through the Telegram Bot API.

Only "how to talk to Telegram" lives here. What to say and when is decided by
the services (notifications) and monitoring (team alerts).
If TELEGRAM_BOT_TOKEN is empty, nothing is sent (the website still works).
"""
import logging
import threading

import httpx

from ..core.config import settings

log = logging.getLogger("beav.telegram")


def enabled() -> bool:
    return bool(settings.telegram_bot_token)


def api_url(method: str) -> str:
    return f"https://api.telegram.org/bot{settings.telegram_bot_token}/{method}"


def bot_link(payload: str) -> str:
    """Deep link that opens the bot with /start <payload>."""
    return f"https://t.me/{settings.telegram_bot_username}?start={payload}"


def send_message(chat_id: str | int, text: str, reply_markup: dict | None = None) -> bool:
    if not enabled() or not chat_id:
        log.info("Telegram disabled, message to %s skipped: %s", chat_id, text[:80])
        return False
    payload: dict = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        r = httpx.post(api_url("sendMessage"), json=payload, timeout=10)
        ok = r.status_code == 200 and r.json().get("ok", False)
    except Exception as exc:
        log.warning("Telegram send failed: %s", exc)
        ok = False

    from ..monitoring import security  # "3 failed deliveries in a row" rule
    security.telegram_delivery(ok)
    return ok


def send_async(chat_id: str | int, text: str) -> None:
    """Send in the background so the API request doesn't wait for Telegram."""
    if enabled() and chat_id:
        threading.Thread(target=send_message, args=(chat_id, text), daemon=True).start()


def send_team_alert(text: str) -> None:
    """Monitoring alerts go to the team's chat (TELEGRAM_ALERT_CHAT_ID)."""
    if settings.telegram_alert_chat_id:
        send_async(settings.telegram_alert_chat_id, text)


def answer_button_press(callback_query_id: str) -> None:
    try:
        httpx.post(api_url("answerCallbackQuery"), json={"callback_query_id": callback_query_id}, timeout=10)
    except Exception:
        pass
