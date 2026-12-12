"""Shared access checks used by several services ("is this person allowed?")."""
from sqlalchemy.orm import Session

from ..core.errors import forbidden, not_found
from ..core.permissions import role_allows
from ..models import Membership, User
from ..repositories import organization_repo


def require_membership(db: Session, org_id: int, user: User, permission: str | None = None) -> Membership:
    """Return the caller's membership in an organization.

    Not a member  -> 404 (we don't reveal that the organization's private data exists, FR-14).
    Member without the needed permission -> 403.
    """
    m = organization_repo.membership(db, org_id, user.id)
    if not m:
        raise not_found("Organization")
    if permission and not role_allows(m.role, permission):
        raise forbidden(f"Your role ({m.role}) does not allow this.")
    return m
