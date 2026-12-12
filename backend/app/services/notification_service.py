"""Notifications (FR-13): the bell on the website + the same message on Telegram."""
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.errors import not_found
from ..integrations import telegram_client
from ..models import Notification, User
from ..repositories import activity_repo, user_repo


def notify(db: Session, user_id: int, kind: str, title: str, body: str = "", link: str = "",
           commit: bool = True) -> None:
    """Save an in-app notification and, if the user linked Telegram, send it there too."""
    db.add(Notification(user_id=user_id, kind=kind, title=title, body=body, link=link))
    if commit:
        db.commit()
    user = user_repo.get(db, user_id)
    if user and user.telegram_id:
        text = f"beav: {title}" + (f"\n{body}" if body else "") + (f"\n{settings.frontend_url}{link}" if link else "")
        telegram_client.send_async(user.telegram_id, text)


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
