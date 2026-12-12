"""Accounts and login sessions.

Privacy note (FR-14): we only store what the platform needs. No email, phone or
real address is collected; volunteers choose what to put in their profile.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..core.database import Base, utcnow

ACCOUNT_TYPES = ("volunteer", "organization")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(f"account_type IN {ACCOUNT_TYPES}", name="ck_users_account_type"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    # "volunteer" or "organization" (organization owners and members)
    account_type: Mapped[str] = mapped_column(String(20))
    is_platform_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_suspended: Mapped[bool] = mapped_column(Boolean, default=False)

    # Telegram verification (FR-09): one Telegram account -> one beav account (unique)
    telegram_id: Mapped[Optional[str]] = mapped_column(String(32), unique=True, nullable=True)
    telegram_username: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    verify_code: Mapped[Optional[str]] = mapped_column(String(16), unique=True, nullable=True)
    verify_code_expires: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Profile (FR-02). Interests/skills drive recommendations (FR-11).
    bio: Mapped[str] = mapped_column(Text, default="")
    city: Mapped[str] = mapped_column(String(80), default="")
    interests: Mapped[list] = mapped_column(JSON, default=list)
    skills: Mapped[list] = mapped_column(JSON, default=list)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    @property
    def is_verified(self) -> bool:
        return self.verified_at is not None


class AuthSession(Base):
    """One row per logged-in device. We store a SHA-256 hash of the token, never the token itself."""

    __tablename__ = "auth_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
