"""Notifications (FR-13): the bell on the website + the same message on Telegram.

Transaction rule (who commits?):
  - `notify()` NEVER commits. It adds the in-app notification to the caller's database session,
    so the notification is saved in the SAME transaction as the change it is about
    (e.g. "application accepted" + its notification are saved together, or not at all).
  - The Telegram copy is an outside side effect, so it can't be part of a database transaction.
    It is queued on the session and sent only AFTER a successful commit (and dropped on rollback).
    Telegram is best effort: if it fails, the business change and the in-app notification stay
    saved, the failure is logged and counted by monitoring ("3 failed deliveries in a row").
"""
import logging

from sqlalchemy import event
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.errors import not_found
from ..integrations import telegram_client
from ..models import Notification, User
from ..repositories import activity_repo, user_repo

log = logging.getLogger("beav.notifications")
_OUTBOX = "telegram_outbox"  # key in session.info: messages waiting for the commit


def notify(db: Session, user_id: int, kind: str, title: str, body: str = "", link: str = "") -> None:
    """Add an in-app notification to the current transaction and queue its Telegram copy.

    The caller commits (together with the change the notification is about).
    """
    db.add(Notification(user_id=user_id, kind=kind, title=title, body=body, link=link))
    user = user_repo.get(db, user_id)
    if user and user.telegram_id:
        text = f"beav: {title}" + (f"\n{body}" if body else "") + (f"\n{settings.frontend_url}{link}" if link else "")
        db.info.setdefault(_OUTBOX, []).append((user.telegram_id, text))


@event.listens_for(Session, "after_commit")
def _send_queued_telegram(session: Session) -> None:
    """Runs after every successful commit: send the queued Telegram copies (never raises)."""
    for chat_id, text in session.info.pop(_OUTBOX, []):
        try:
            telegram_client.send_async(chat_id, text)
        except Exception:
            log.exception("Could not start Telegram delivery (the in-app notification is saved)")


@event.listens_for(Session, "after_rollback")
def _drop_queued_telegram(session: Session) -> None:
    """The change was not saved, so nobody should be told about it."""
    session.info.pop(_OUTBOX, None)


def list_for(db: Session, user: User, unread_only: bool, limit: int) -> tuple[list[Notification], int]:
    return activity_repo.notifications_of(db, user.id, unread_only, limit), activity_repo.unread_count(db, user.id)


def mark_read(db: Session, user: User, notification_id: int) -> Notification:
    n = activity_repo.notification(db, notification_id)
    if not n or n.user_id != user.id:
        raise not_found("Notification")
    n.read = True
    db.commit()
    return n


def mark_all_read(db: Session, user: User) -> None:
    for n in activity_repo.notifications_of(db, user.id, unread_only=True, limit=10_000):
        n.read = True
    db.commit()
