"""Registration forms (FR-03) and volunteers' applications to them (FR-04, FR-05)."""
from datetime import date, datetime
from typing import Optional

from sqlalchemy import JSON, CheckConstraint, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base, utcnow
from .organization import Organization
from .user import User

FORM_STATUSES = ("draft", "published", "closed")
SUBMISSION_STATUSES = ("pending", "accepted", "waitlisted", "rejected", "withdrawn")


class Form(Base):
    __tablename__ = "forms"
    __table_args__ = (
        CheckConstraint(f"status IN {FORM_STATUSES}", name="ck_forms_status"),
        CheckConstraint("capacity IS NULL OR (capacity >= 1 AND capacity <= 10000)", name="ck_forms_capacity"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    created_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text, default="")
    location: Mapped[str] = mapped_column(String(120), default="")
    event_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    capacity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="draft")
    tags: Mapped[list] = mapped_column(JSON, default=list)
    # [{id, label, type, required, options}], checked by app/schemas/form.py
    questions: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    organization: Mapped[Organization] = relationship()


class Submission(Base):
    """One volunteer's application to one form. A volunteer can apply to a form only once."""

    __tablename__ = "submissions"
    __table_args__ = (
        UniqueConstraint("form_id", "volunteer_id", name="uq_submission_form_volunteer"),
        CheckConstraint(f"status IN {SUBMISSION_STATUSES}", name="ck_submissions_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    form_id: Mapped[int] = mapped_column(ForeignKey("forms.id", ondelete="CASCADE"), index=True)
    volunteer_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    form: Mapped[Form] = relationship()
    volunteer: Mapped[User] = relationship()
