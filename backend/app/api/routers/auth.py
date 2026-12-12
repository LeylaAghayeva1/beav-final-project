"""HTTP routes: register/login (FR-01), Telegram verification (FR-09), own profile (FR-02)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import success
from ...models import User
from ...schemas.auth import DevVerifyIn, LoginIn, PasswordChange, ProfileUpdate, RegisterIn
from ...services import auth_service, profile_service
from .. import serializers as S
from ..deps import bearer_token, current_user

router = APIRouter(tags=["auth"])


def _verification(db: Session, user: User) -> dict:
    info = auth_service.verification_info(db, user)
    return {**info, "expires_at": S.iso(info["expires_at"])}


@router.post("/auth/register", status_code=201)
def register(body: RegisterIn, db: Session = Depends(get_db)):
    user, token = auth_service.register(db, body.username, body.display_name, body.password, body.account_type)
    return success({"token": token, "user": S.me(user), "verification": _verification(db, user)},
                   "Account created. Verify it with our Telegram bot to continue.", status_code=201)


@router.post("/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user, token = auth_service.login(db, body.username, body.password)
    return success({"token": token, "user": S.me(user)}, "Logged in.")


@router.post("/auth/logout")
def logout(token: str = Depends(bearer_token), _: User = Depends(current_user), db: Session = Depends(get_db)):
    auth_service.logout(db, token)
    return success(None, "Logged out.")


@router.get("/auth/me")
def me(user: User = Depends(current_user)):
    return success(S.me(user))


# ---------------------------------------------------------------- Telegram verification

@router.get("/auth/telegram")
def telegram_status(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.is_verified:
        return success({"verified": True, "telegram_username": user.telegram_username})
    return success({"verified": False, **_verification(db, user)})


@router.post("/auth/telegram/dev-verify")
def dev_verify(body: DevVerifyIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """DEV_MODE only: pretend the user sent /start <code> to the bot."""
    verified = auth_service.dev_verify(db, user, body.telegram_id, body.telegram_username)
    return success(S.me(verified), "Telegram account linked (simulated).")


# ---------------------------------------------------------------- own profile

@router.patch("/me")
def update_profile(body: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    updated = profile_service.update_profile(db, user, body.model_dump(exclude_none=True))
    return success(S.me(updated), "Profile updated.")


@router.post("/me/password")
def change_password(body: PasswordChange, user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile_service.change_password(db, user, body.current_password, body.new_password)
    return success(None, "Password changed.")


@router.delete("/me")
def delete_account(user: User = Depends(current_user), db: Session = Depends(get_db)):
    profile_service.delete_account(db, user)
    return success(None, "Account deleted.")
