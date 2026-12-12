"""Invitation links that let an owner bring teammates into an organization (FR-15).

Used by both the website and the Telegram bot (Accept / Decline buttons).
"""
from datetime import timedelta

from sqlalchemy.orm import Session

from ..core.config import settings
from ..core.database import utcnow
from ..core.errors import ApiError, conflict, not_found
from ..core.security import new_invite_token
from ..models import Invitation, Membership, Organization, User
from ..monitoring import security
from ..repositories import organization_repo
from . import notification_service
from .access import require_membership


def list_for_org(db: Session, user: User, org_id: int) -> list[Invitation]:
    require_membership(db, org_id, user, "invite")
    return organization_repo.invitations_of_org(db, org_id)


def create(db: Session, user: User, org_id: int, role: str) -> Invitation:
    require_membership(db, org_id, user, "invite")
    inv = Invitation(org_id=org_id, token=new_invite_token(), role=role, created_by=user.id,
                     expires_at=utcnow() + timedelta(days=settings.invitation_days))
    db.add(inv)
    db.commit()
    return inv


def revoke(db: Session, user: User, org_id: int, invitation_id: int) -> Invitation:
    require_membership(db, org_id, user, "invite")
    inv = organization_repo.invitation(db, invitation_id)
    if not inv or inv.org_id != org_id:
        raise not_found("Invitation")
    if inv.status != "pending":
        raise conflict(f"This invitation is already {inv.status}.")
    inv.status = "revoked"
    db.commit()
    return inv


def get_valid(db: Session, token: str) -> Invitation:
    """The invitation for `token` if it can still be used. Every bad use is counted by monitoring."""
    inv = organization_repo.invitation_by_token(db, token)
    if not inv:
        security.invalid_invitation("unknown token")
        raise ApiError(404, "INVALID_INVITATION", "This invitation link is not valid.")
    if inv.status != "pending":
        security.invalid_invitation(f"status={inv.status}")
        raise ApiError(410, "INVALID_INVITATION", f"This invitation was already {inv.status}.")
    if inv.expires_at < utcnow():
        security.invalid_invitation("expired")
        raise ApiError(410, "INVALID_INVITATION", "This invitation has expired. Ask the owner for a new link.")
    return inv


def accept(db: Session, token: str, user: User) -> Organization:
    inv = get_valid(db, token)
    if not user.is_verified:
        raise ApiError(403, "NOT_VERIFIED", "Verify your Telegram account before accepting the invitation.")
    if user.account_type != "organization":
        raise ApiError(400, "WRONG_ACCOUNT_TYPE",
                       "Invitations are for organization accounts. Register an organization account to join.")
    if organization_repo.is_member(db, inv.org_id, user.id):
        raise conflict("You are already a member of this organization.")
    db.add(Membership(org_id=inv.org_id, user_id=user.id, role=inv.role))
    inv.status = "accepted"
    inv.used_by = user.id
    db.commit()
    if inv.created_by:
        notification_service.notify(db, inv.created_by, "member_joined",
                                    f"{user.display_name} joined {inv.organization.name}",
                                    f"Role: {inv.role}", f"/org/{inv.org_id}/members")
    return inv.organization


def decline(db: Session, token: str, user: User | None) -> None:
    inv = get_valid(db, token)
    inv.status = "declined"
    inv.used_by = user.id if user else None
    db.commit()
    if inv.created_by:
        notification_service.notify(db, inv.created_by, "invite_declined", "An invitation was declined",
                                    f"{inv.organization.name} · role {inv.role}", f"/org/{inv.org_id}/members")
