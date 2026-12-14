"""Accounts: register, log in/out, find who a token belongs to, Telegram verification (FR-01, FR-09)."""
from datetime import timedelta

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import utcnow
from ..core.errors import ApiError, conflict
from ..core.security import hash_password, hash_token, new_session_token, new_verify_code, verify_password
from ..integrations.telegram_client import bot_link
from ..models import User
from ..monitoring import events, security
from ..repositories import user_repo
from . import notification_service

# Ported from our Assignment 2 prototype (api-prototype/beav-api/app/auth.py, Leyla Aghayeva).
# In the prototype these fixed tokens were the only way to log in. In beav they still work
# in DEV_MODE, so the Postman collection and demos keep working. Production rejects them.
DEMO_TOKENS = {
    "user-a-token": "greenbaku",  # owner of "Green Baku"
    "user-b-token": "helpganja",  # owner of "Help Ganja"
    "admin-token": "admin",       # platform administrator
}


def _start_session(db: Session, user: User) -> str:
    token = new_session_token()
    user_repo.add_session(db, hash_token(token), user.id, utcnow() + timedelta(days=settings.session_days))
    db.commit()
    return token


def register(db: Session, username: str, display_name: str, password: str, account_type: str) -> tuple[User, str]:
    if user_repo.by_username(db, username):
        raise conflict("This username is taken.")
    user = User(username=username, display_name=display_name, password_hash=hash_password(password),
                account_type=account_type, interests=[], skills=[])
    db.add(user)
    db.commit()
    return user, _start_session(db, user)


def login(db: Session, username: str, password: str) -> tuple[User, str]:
    if security.login_locked(username):
        raise ApiError(429, "TOO_MANY_ATTEMPTS", "Too many failed attempts. Please wait 15 minutes and try again.")
    user = user_repo.by_username(db, username)
    if not user or not verify_password(password, user.password_hash):
        if security.failed_login(username) and user:
            notification_service.notify(
                db, user.id, "security", "Multiple failed login attempts",
                "Someone tried to log in to your account 5 times. If it wasn't you, change your password.", "/profile")
            db.commit()
        raise ApiError(401, "INVALID_CREDENTIALS", "Wrong username or password.")
    if user.is_suspended:
        raise ApiError(403, "SUSPENDED", "This account is suspended. Contact the beav team.")
    security.successful_login(username)
    return user, _start_session(db, user)


def logout(db: Session, token: str) -> None:
    session = user_repo.get_session(db, hash_token(token))
    if session:
        db.delete(session)
        db.commit()


def user_for_token(db: Session, token: str) -> User | None:
    """The user a bearer token belongs to, or None if the token is unknown or expired."""
    if settings.dev_mode and token in DEMO_TOKENS:
        return user_repo.by_username(db, DEMO_TOKENS[token])
    session = user_repo.get_session(db, hash_token(token))
    if session and session.expires_at >= utcnow():
        return user_repo.get(db, session.user_id)
    return None


# ---------------------------------------------------------------- Telegram verification (FR-09)

def verification_info(db: Session, user: User) -> dict:
    """Make sure the user has a fresh code and return how to verify."""
    if not user.verify_code or not user.verify_code_expires or user.verify_code_expires < utcnow():
        user.verify_code = new_verify_code()
        user.verify_code_expires = utcnow() + timedelta(minutes=settings.verify_code_minutes)
        db.commit()
    return {
        "code": user.verify_code,
        "expires_at": user.verify_code_expires,
        "bot_username": settings.telegram_bot_username,
        "bot_link": bot_link(user.verify_code),
        "dev_mode": settings.dev_mode,
    }


def link_telegram(db: Session, code: str, telegram_id: str, telegram_username: str | None) -> User:
    """Link a Telegram account to the beav account that owns `code`. One Telegram account = one beav account."""
    code = (code or "").strip().upper()
    user = user_repo.by_verify_code(db, code)
    if not user or not user.verify_code_expires or user.verify_code_expires < utcnow():
        raise ApiError(400, "INVALID_CODE", "This verification code is invalid or expired. Get a new one on beav.")
    owner = user_repo.by_telegram_id(db, telegram_id)
    if owner and owner.id != user.id:
        security.duplicate_registration(telegram_id)
        raise conflict("This Telegram account is already linked to another beav account.", "DUPLICATE_TELEGRAM")
    user.telegram_id = str(telegram_id)
    user.telegram_username = telegram_username
    user.verified_at = utcnow()
    user.verify_code = None
    user.verify_code_expires = None
    db.commit()
    events.record_event("INFO", "account_verified", f"Account @{user.username} verified via Telegram.",
                        notify_team=False)
    return user


def dev_verify(db: Session, user: User, telegram_id: str, telegram_username: str | None) -> User:
    """DEV_MODE only: pretend the user sent /start <code> to the bot."""
    if not settings.dev_mode:
        raise ApiError(404, "NOT_FOUND", "This endpoint does not exist.")
    if user.is_verified:
        raise conflict("Your account is already verified.")
    code = verification_info(db, user)["code"]
    return link_telegram(db, code, telegram_id, telegram_username)
