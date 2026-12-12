"""A person's own profile, password and account deletion (FR-02, FR-14)."""
from sqlalchemy.orm import Session

from ..core.errors import ApiError, conflict
from ..core.security import hash_password, verify_password
from ..models import User
from ..repositories import organization_repo


def update_profile(db: Session, user: User, changes: dict) -> User:
    """`changes` only contains the fields the person sent (already validated by the schema)."""
    for field, value in changes.items():
        setattr(user, field, value)
    db.commit()
    return user


def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.password_hash):
        raise ApiError(400, "VALIDATION_ERROR", "Current password is wrong.",
                       [{"field": "current_password", "message": "Does not match"}])
    user.password_hash = hash_password(new_password)
    db.commit()


def delete_account(db: Session, user: User) -> None:
    """People can remove their data. Owners must hand over or delete their organizations first."""
    if organization_repo.owned_by(db, user.id):
        raise conflict("Delete your organizations first (or ask us to transfer them).")
    db.delete(user)
    db.commit()
