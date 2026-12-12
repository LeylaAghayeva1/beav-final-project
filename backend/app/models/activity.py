"""Smaller tables: notifications, AI summaries, monitoring events and user reports."""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.database import Base, utcnow
from .user import User

EVENT_LEVELS = ("INFO", "WARNING", "ALERT")
REPORT_TARGETS = ("message", "group", "form", "user", "other")
REPORT_STATUSES = ("open", "resolved")


class Notification(Base):
    """In-app notification (the bell). The same text is also sent by Telegram (FR-13)."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(160))
    body: Mapped[str] = mapped_column(Text, default="")
    link: Mapped[str] = mapped_column(String(200), default="")
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AiSummary(Base):
    """A saved AI summary of a form's answers (FR-12). provider = "nemotron" or "rules"."""

    __tablename__ = "ai_summaries"

    id: Mapped[int] = mapped_column(primary_key=True)
    form_id: Mapped[int] = mapped_column(ForeignKey("forms.id", ondelete="CASCADE"), index=True)
    provider: Mapped[str] = mapped_column(String(20))
    content: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class SecurityEvent(Base):
    """Monitoring log that platform administrators review on the Admin page."""

    __tablename__ = "security_events"
    __table_args__ = (CheckConstraint(f"level IN {EVENT_LEVELS}", name="ck_security_events_level"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str] = mapped_column(String(10))
    kind: Mapped[str] = mapped_column(String(40), index=True)
    message: Mapped[str] = mapped_column(Text)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, index=True)


class Report(Base):
    """Issues reported by users (e.g. an inappropriate group message)."""

    __tablename__ = "reports"
    __table_args__ = (
        CheckConstraint(f"target_type IN {REPORT_TARGETS}", name="ck_reports_target_type"),
        CheckConstraint(f"status IN {REPORT_STATUSES}", name="ck_reports_status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    target_type: Mapped[str] = mapped_column(String(20))
    target_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    reason: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    reporter: Mapped[User] = relationship()
