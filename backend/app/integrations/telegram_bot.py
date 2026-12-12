"""The Telegram bot worker: reads messages people send to the bot and reacts.

    /start <code>        -> verify a beav account (FR-09)
    /start inv_<token>   -> show an invitation with Accept / Decline buttons (FR-15)

The bot only translates Telegram messages into service calls; the rules
themselves are in services/auth_service.py and services/invitation_service.py,
the same code the website uses.
"""
import logging
import threading
import time

import httpx

from ..core.config import settings
from ..core.database import SessionLocal
from ..core.errors import ApiError
from . import telegram_client as tg

log = logging.getLogger("beav.telegram")
_stop = threading.Event()


def _handle_start(db, chat_id: int, sender: dict, arg: str) -> None:
    from ..services import auth_service, invitation_service

    if arg.startswith("inv_"):
        token = arg[4:]
        inv = invitation_service.get_valid(db, token)
        tg.send_message(chat_id, f"You are invited to join \"{inv.organization.name}\" as {inv.role}.",
                        {"inline_keyboard": [[{"text": "Accept", "callback_data": f"ia:{token}"},
                                              {"text": "Decline", "callback_data": f"id:{token}"}]]})
    elif arg:
        user = auth_service.link_telegram(db, arg, str(sender.get("id")), sender.get("username"))
        tg.send_message(chat_id, f"Done! Your beav account @{user.username} is verified. "
                                 f"Go back to {settings.frontend_url}")
    else:
        tg.send_message(chat_id, "Hi, I'm the beav bot. Open beav, go to 'Verify Telegram' "
                                 "and press the button there to link your account.")


def _handle_button(db, cb: dict) -> None:
    from ..repositories import user_repo
    from ..services import invitation_service

    chat_id = cb["message"]["chat"]["id"]
    tg.answer_button_press(cb["id"])
    action, _, token = cb.get("data", "").partition(":")
    user = user_repo.by_telegram_id(db, str(cb["from"]["id"]))
    if action == "ia":
        if not user:
            tg.send_message(chat_id, f"Please register at {settings.frontend_url}/invite/{token} "
                                     "and verify this Telegram account first.")
            return
        org = invitation_service.accept(db, token, user)
        tg.send_message(chat_id, f"Welcome to {org.name}! Open {settings.frontend_url}/org/{org.id}")
    elif action == "id":
        invitation_service.decline(db, token, user)
        tg.send_message(chat_id, "Invitation declined.")


def handle_update(update: dict) -> None:
    with SessionLocal() as db:
        msg = update.get("message")
        cb = update.get("callback_query")
        chat_id = msg["chat"]["id"] if msg else cb["message"]["chat"]["id"] if cb else None
        try:
            if msg and msg.get("text", "").startswith("/start"):
                parts = msg["text"].split(maxsplit=1)
                _handle_start(db, chat_id, msg.get("from", {}), parts[1].strip() if len(parts) > 1 else "")
            elif cb:
                _handle_button(db, cb)
        except ApiError as e:  # a rule said no (expired code, used invitation...): tell the person why
            tg.send_message(chat_id, e.message)


def _poll_loop() -> None:
    offset = 0
    log.info("Telegram bot polling started (@%s)", settings.telegram_bot_username)
    while not _stop.is_set():
        try:
            r = httpx.get(tg.api_url("getUpdates"), params={"timeout": 25, "offset": offset}, timeout=35)
            for update in r.json().get("result", []):
                offset = update["update_id"] + 1
                try:
                    handle_update(update)
                except Exception:
                    log.exception("Failed to handle Telegram update")
        except Exception as exc:
            log.warning("Telegram polling error: %s", exc)
            time.sleep(5)


def start() -> None:
    if tg.enabled():
        threading.Thread(target=_poll_loop, daemon=True, name="telegram-bot").start()


def stop() -> None:
    _stop.set()
