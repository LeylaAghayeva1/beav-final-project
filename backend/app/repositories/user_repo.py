"""Database queries for users and login sessions."""
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import AuthSession, User


# ---------------------------------------------------------------- users

def get(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def by_username(db: Session, username: str) -> User | None:
    """Case-insensitive: "VOL_AYLIN" and "vol_aylin" are the same account."""
    return db.scalar(select(User).where(User.username.ilike(username)))


def by_telegram_id(db: Session, telegram_id: str) -> User | None:
    return db.scalar(select(User).where(User.telegram_id == str(telegram_id)))


def by_verify_code(db: Session, code: str) -> User | None:
    return db.scalar(select(User).where(User.verify_code == code))


def search(db: Session, q: str = "", limit: int = 100) -> list[User]:
    stmt = select(User)
    if q:
        stmt = stmt.where(User.username.ilike(f"%{q}%") | User.display_name.ilike(f"%{q}%"))
    return list(db.scalars(stmt.order_by(User.id.desc()).limit(limit)))


def platform_admins(db: Session) -> list[User]:
    return list(db.scalars(select(User).where(User.is_platform_admin.is_(True))))


def count(db: Session, *where) -> int:
    return db.scalar(select(func.count()).select_from(User).where(*where))


# ---------------------------------------------------------------- sessions

def add_session(db: Session, token_hash: str, user_id: int, expires_at: datetime) -> None:
    db.add(AuthSession(token_hash=token_hash, user_id=user_id, expires_at=expires_at))


def get_session(db: Session, token_hash: str) -> AuthSession | None:
    return db.get(AuthSession, token_hash)


def delete_sessions_of(db: Session, user_id: int) -> None:
    for s in db.scalars(select(AuthSession).where(AuthSession.user_id == user_id)):
        db.delete(s)
