"""Platform administration: overview numbers, monitoring, users and reported issues."""
from datetime import timedelta

from sqlalchemy.orm import Session

from ..core.database import utcnow
from ..core.errors import conflict, not_found
from ..models import Report, User
from ..monitoring import metrics
from ..monitoring.events import record_event
from ..repositories import activity_repo, form_repo, group_repo, organization_repo, user_repo
from . import notification_service


def overview(db: Session) -> dict:
    return {
        "users": user_repo.count(db),
        "volunteers": user_repo.count(db, User.account_type == "volunteer"),
        "organization_accounts": user_repo.count(db, User.account_type == "organization"),
        "unverified": user_repo.count(db, User.verified_at.is_(None)),
        "suspended": user_repo.count(db, User.is_suspended.is_(True)),
        "organizations": organization_repo.count(db),
        "forms": form_repo.count(db),
        "applications": form_repo.count_submissions(db),
        "groups": group_repo.count(db),
        "open_reports": activity_repo.count_open_reports(db),
        "warnings": activity_repo.count_warnings(db),
    }


def monitoring_snapshot(db: Session) -> dict:
    """Live metrics with thresholds (from monitoring/rules.py) + business numbers from the database."""
    now = utcnow()
    return {
        "metrics": metrics.current_values(),
        "business": {
            "applications_last_24h": form_repo.count_submissions(db, since=now - timedelta(days=1)),
            "applications_last_7_days": form_repo.count_submissions(db, since=now - timedelta(days=7)),
        },
        "ai": metrics.ai_summary_numbers(),
    }


def events(db: Session, level: str, limit: int):
    return activity_repo.events(db, level, limit)


# ---------------------------------------------------------------- users

def users(db: Session, q: str) -> list[User]:
    return user_repo.search(db, q)


def set_suspended(db: Session, admin: User, user_id: int, suspended: bool) -> User:
    u = user_repo.get(db, user_id)
    if not u:
        raise not_found("User")
    if u.id == admin.id:
        raise conflict("You can't suspend yourself.")
    u.is_suspended = suspended
    if suspended:  # log them out everywhere
        user_repo.delete_sessions_of(db, u.id)
    db.commit()
    action = "suspended" if suspended else "unsuspended"
    record_event("INFO", f"user_{action[:-2]}", f"@{u.username} was {action} by @{admin.username}.",
                        notify_team=False)
    return u


# ---------------------------------------------------------------- reports (moderation)

def reports(db: Session, status: str) -> list[Report]:
    return activity_repo.reports(db, status)


def create_report(db: Session, user: User, fields: dict) -> Report:
    r = Report(reporter_id=user.id, **fields)
    db.add(r)
    db.commit()
    return r


def resolve_report(db: Session, report_id: int) -> Report:
    r = activity_repo.report(db, report_id)
    if not r:
        raise not_found("Report")
    r.status = "resolved"
    db.commit()
    notification_service.notify(db, r.reporter_id, "report_resolved", "Your report was reviewed",
                                "Thank you for helping.")
    return r
