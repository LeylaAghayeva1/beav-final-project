"""Database queries for notifications, AI summaries, monitoring events and reports."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import AiSummary, Notification, Report, SecurityEvent


# ---------------------------------------------------------------- notifications

def notifications_of(db: Session, user_id: int, unread_only: bool = False, limit: int = 30) -> list[Notification]:
    stmt = select(Notification).where(Notification.user_id == user_id)
    if unread_only:
        stmt = stmt.where(Notification.read.is_(False))
    return list(db.scalars(stmt.order_by(Notification.id.desc()).limit(limit)))


def unread_count(db: Session, user_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Notification).where(
        Notification.user_id == user_id, Notification.read.is_(False)))


def notification(db: Session, notification_id: int) -> Notification | None:
    return db.get(Notification, notification_id)


def users_with_unread_link(db: Session, link: str, user_ids: list[int]) -> set[int]:
    """Who already has an unread notification pointing to `link` (used to avoid spam)."""
    return set(db.scalars(select(Notification.user_id).where(
        Notification.link == link, Notification.read.is_(False), Notification.user_id.in_(user_ids or [-1]))))


# ---------------------------------------------------------------- AI summaries

def latest_summary(db: Session, form_id: int) -> AiSummary | None:
    return db.scalar(select(AiSummary).where(AiSummary.form_id == form_id).order_by(AiSummary.id.desc()))


# ---------------------------------------------------------------- monitoring events

def events(db: Session, level: str = "", limit: int = 50) -> list[SecurityEvent]:
    stmt = select(SecurityEvent)
    if level:
        stmt = stmt.where(SecurityEvent.level == level.upper())
    return list(db.scalars(stmt.order_by(SecurityEvent.id.desc()).limit(limit)))


def count_warnings(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(SecurityEvent).where(SecurityEvent.level != "INFO"))


# ---------------------------------------------------------------- reports

def report(db: Session, report_id: int) -> Report | None:
    return db.get(Report, report_id)


def reports(db: Session, status: str = "open", limit: int = 100) -> list[Report]:
    stmt = select(Report)
    if status:
        stmt = stmt.where(Report.status == status)
    return list(db.scalars(stmt.order_by(Report.id.desc()).limit(limit)))


def count_open_reports(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Report).where(Report.status == "open"))
