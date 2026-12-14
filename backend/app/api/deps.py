"""FastAPI dependencies: "who is calling and what kind of account do they have?"

Routes ask for one of these instead of repeating the checks:

    current_user   any logged-in, not-suspended user          (401 / 403 SUSPENDED)
    verified_user  + Telegram verified (FR-09)                (403 NOT_VERIFIED)
    volunteer_user + volunteer account                        (403)
    admin_user     platform administrator                     (404, so the admin area isn't advertised)
"""
from fastapi import Depends, Header
from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import get_db
from ..core.errors import ApiError, forbidden, not_found
from ..models import User
from ..services import auth_service

AUTH_HEADER = {"WWW-Authenticate": "Bearer"}


def read_bearer(authorization: str | None) -> str:
    """Return the token from 'Authorization: Bearer <token>' or stop with 401.

    Ported from our Assignment 2 prototype (api-prototype/beav-api/app/auth.py, Leyla Aghayeva):
    same messages for a missing header and a badly formatted one.
    """
    if not authorization:
        raise ApiError(401, "UNAUTHORIZED", "Authentication token is missing. Send 'Authorization: Bearer <token>'.",
                       headers=AUTH_HEADER)
    scheme, _, token = authorization.partition(" ")
    if scheme != "Bearer" or not token.strip():
        raise ApiError(401, "UNAUTHORIZED", "Authorization header must be in the format 'Bearer <token>'.",
                       headers=AUTH_HEADER)
    return token.strip()


def bearer_token(authorization: str | None = Header(default=None)) -> str:
    return read_bearer(authorization)


def current_user(token: str = Depends(bearer_token), db: Session = Depends(get_db)) -> User:
    user = auth_service.user_for_token(db, token)
    if not user:
        raise ApiError(401, "UNAUTHORIZED", "Authentication token is invalid.", headers=AUTH_HEADER)
    if user.is_suspended:
        raise ApiError(403, "SUSPENDED", "This account is suspended. Contact the beav team.")
    return user


def verified_user(user: User = Depends(current_user)) -> User:
    """FR-09: features are locked until the Telegram account is verified."""
    if not user.is_verified and not user.is_platform_admin:
        raise ApiError(403, "NOT_VERIFIED", "Verify your account with our Telegram bot first.")
    return user


def volunteer_user(user: User = Depends(verified_user)) -> User:
    if user.account_type != "volunteer":
        raise forbidden("Only volunteer accounts can do this.")
    return user


def admin_user(user: User = Depends(current_user)) -> User:
    if not user.is_platform_admin:
        raise not_found("Page")
    return user


def dev_mode_only() -> None:
    """Demo-only routes answer 404 unless DEV_MODE=true (checked on every request, not only at start)."""
    if not settings.dev_mode:
        raise not_found("Page")
