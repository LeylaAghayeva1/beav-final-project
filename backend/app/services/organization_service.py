"""Organization workspaces and their members (FR-15)."""
from sqlalchemy.orm import Session

from ..core.errors import forbidden, not_found
from ..models import Membership, Organization, User
from ..repositories import organization_repo
from . import notification_service
from .access import require_membership


def my_memberships(db: Session, user: User) -> list[Membership]:
    return organization_repo.memberships_of_user(db, user.id)


def create(db: Session, user: User, name: str, description: str) -> Membership:
    if user.account_type != "organization":
        raise forbidden("Only organization accounts can create organizations.")
    org = Organization(name=name, description=description, owner_id=user.id)
    db.add(org)
    db.flush()  # gives org an id
    m = Membership(org_id=org.id, user_id=user.id, role="owner")
    db.add(m)
    db.commit()
    db.refresh(org)
    return m


def get(db: Session, user: User, org_id: int) -> Membership:
    return require_membership(db, org_id, user)


def update(db: Session, user: User, org_id: int, changes: dict) -> Membership:
    m = require_membership(db, org_id, user, "manage_org")
    for k, v in changes.items():
        setattr(m.organization, k, v)
    db.commit()
    return m


def delete(db: Session, user: User, org_id: int) -> None:
    m = require_membership(db, org_id, user, "manage_org")
    db.delete(m.organization)
    db.commit()


# ---------------------------------------------------------------- members

def members(db: Session, user: User, org_id: int) -> list[Membership]:
    require_membership(db, org_id, user)
    return organization_repo.members_of_org(db, org_id)


def _target(db: Session, org_id: int, membership_id: int) -> Membership:
    target = organization_repo.membership_by_id(db, membership_id)
    if not target or target.org_id != org_id:
        raise not_found("Member")
    if target.role == "owner":
        raise forbidden("The owner's role cannot be changed or removed.")
    return target


def change_role(db: Session, user: User, org_id: int, membership_id: int, role: str) -> Membership:
    require_membership(db, org_id, user, "invite")
    target = _target(db, org_id, membership_id)
    target.role = role
    db.commit()
    notification_service.notify(db, target.user_id, "role_changed",
                                f"Your role in {target.organization.name} is now {role}", link=f"/org/{org_id}")
    return target


def remove_member(db: Session, user: User, org_id: int, membership_id: int) -> bool:
    """Owner removes someone, or a member leaves. Returns True if the caller left."""
    me = require_membership(db, org_id, user)
    target = _target(db, org_id, membership_id)
    left = target.user_id == user.id
    if not left and me.role != "owner":
        raise forbidden("Only the owner can remove other members.")
    db.delete(target)
    db.commit()
    return left
