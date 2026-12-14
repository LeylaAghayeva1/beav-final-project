"""Database queries for forms and submissions (applications)."""
from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import Form, Submission

# Statuses that take a spot on a form with limited capacity
ACTIVE_STATUSES = ("pending", "accepted")


# ---------------------------------------------------------------- forms

def get(db: Session, form_id: int) -> Form | None:
    return db.get(Form, form_id)


def lock_form_row(db: Session, form_id: int) -> None:
    """PostgreSQL: lock the form row until commit/rollback (other transactions wait). SQLite: no-op."""
    if db.get_bind().dialect.name != "sqlite":
        db.execute(select(Form.id).where(Form.id == form_id).with_for_update())


def published(db: Session, q: str = "", org_id: int | None = None) -> list[Form]:
    """Published forms, soonest event first, optionally filtered by a search word or organization."""
    stmt = select(Form).where(Form.status == "published")
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Form.title.ilike(like), Form.description.ilike(like), Form.location.ilike(like)))
    if org_id:
        stmt = stmt.where(Form.org_id == org_id)
    return list(db.scalars(stmt.order_by(Form.event_date.is_(None), Form.event_date, Form.id.desc())))


def published_tags(db: Session) -> list[list[str]]:
    return list(db.scalars(select(Form.tags).where(Form.status == "published")))


def of_org(db: Session, org_id: int, status: str | None = None) -> list[Form]:
    stmt = select(Form).where(Form.org_id == org_id)
    if status:
        stmt = stmt.where(Form.status == status)
    return list(db.scalars(stmt.order_by(Form.updated_at.desc())))


def all_forms(db: Session, status: str | None = None) -> list[Form]:
    stmt = select(Form)
    if status:
        stmt = stmt.where(Form.status == status)
    return list(db.scalars(stmt.order_by(Form.id)))


def title_taken(db: Session, org_id: int, title: str, exclude_id: int | None = None) -> bool:
    """Same title in the same organization, ignoring capital letters."""
    stmt = select(Form.id).where(Form.org_id == org_id, func.lower(Form.title) == title.lower())
    if exclude_id is not None:
        stmt = stmt.where(Form.id != exclude_id)
    return db.scalar(stmt) is not None


def count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Form))


# ---------------------------------------------------------------- submissions

def submission(db: Session, submission_id: int) -> Submission | None:
    return db.get(Submission, submission_id)


def submission_of(db: Session, form_id: int, volunteer_id: int) -> Submission | None:
    return db.scalar(select(Submission).where(Submission.form_id == form_id, Submission.volunteer_id == volunteer_id))


def submissions_of_form(db: Session, form_id: int, status: str = "", include_withdrawn: bool = True) -> list[Submission]:
    stmt = select(Submission).where(Submission.form_id == form_id)
    if status:
        stmt = stmt.where(Submission.status == status)
    if not include_withdrawn:
        stmt = stmt.where(Submission.status != "withdrawn")
    return list(db.scalars(stmt.order_by(Submission.created_at)))


def submissions_of_forms(db: Session, form_ids: list[int]) -> list[Submission]:
    return list(db.scalars(select(Submission).where(Submission.form_id.in_(form_ids or [-1]))))


def submissions_of_volunteer(db: Session, volunteer_id: int) -> list[Submission]:
    return list(db.scalars(select(Submission).where(Submission.volunteer_id == volunteer_id)
                           .order_by(Submission.created_at.desc())))


def applied_form_ids(db: Session, volunteer_id: int) -> set[int]:
    return set(db.scalars(select(Submission.form_id).where(Submission.volunteer_id == volunteer_id)))


def my_statuses(db: Session, volunteer_id: int, form_ids: list[int]) -> dict[int, str]:
    """{form_id: my application status} for a list of forms."""
    return dict(db.execute(select(Submission.form_id, Submission.status).where(
        Submission.volunteer_id == volunteer_id, Submission.form_id.in_(form_ids or [-1]))).all())


def taken_counts(db: Session, form_ids: list[int]) -> dict[int, int]:
    """{form_id: number of spots taken (pending + accepted)}."""
    if not form_ids:
        return {}
    return dict(db.execute(select(Submission.form_id, func.count()).where(
        Submission.form_id.in_(form_ids), Submission.status.in_(ACTIVE_STATUSES))
        .group_by(Submission.form_id)).all())


def application_counts(db: Session, form_ids: list[int]) -> dict[int, int]:
    """{form_id: number of applications that were not withdrawn}."""
    return dict(db.execute(select(Submission.form_id, func.count()).where(
        Submission.form_id.in_(form_ids or [-1]), Submission.status != "withdrawn")
        .group_by(Submission.form_id)).all())


def has_submissions(db: Session, form_id: int) -> bool:
    return bool(db.scalar(select(func.count()).select_from(Submission).where(Submission.form_id == form_id)))


def count_submissions(db: Session, since: datetime | None = None) -> int:
    stmt = select(func.count()).select_from(Submission)
    if since is not None:
        stmt = stmt.where(Submission.created_at >= since)
    return db.scalar(stmt)
