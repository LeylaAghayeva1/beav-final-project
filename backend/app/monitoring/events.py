"""Record a monitoring event and tell the team.

One function, `record_event`, is used by every rule. It:
  1. writes the event to the server log,
  2. saves it to the database (admins see it on the Admin page),
  3. for WARNING/ALERT: sends it to the team's Telegram chat and to the
     platform admins' in-app notifications (the bell), so someone always sees it.
"""
import logging

from ..core.database import SessionLocal

log = logging.getLogger("beav.monitoring")


def record_event(level: str, kind: str, message: str, detail: dict | None = None, notify_team: bool = True) -> None:
    text = f"[{level}] {message}"
    log.info(text) if level == "INFO" else log.warning(text)

    # Monitoring must never break the request that triggered it, so every step is protected.
    try:
        from ..models import Notification, SecurityEvent
        from ..repositories import user_repo

        with SessionLocal() as db:
            db.add(SecurityEvent(level=level, kind=kind, message=message, detail=detail or {}))
            if notify_team and level != "INFO":
                for admin in user_repo.platform_admins(db):
                    title = f"{level}: {message.split('. What to do')[0]}"[:160]
                    db.add(Notification(user_id=admin.id, kind="monitoring_alert", title=title,
                                        body=message, link="/admin"))
            db.commit()
    except Exception:
        log.exception("Could not store monitoring event")

    if notify_team and level != "INFO":
        from ..integrations import telegram_client

        telegram_client.send_team_alert(text)
