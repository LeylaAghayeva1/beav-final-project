"""Database queries for organizations, memberships and invitations."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..models import Invitation, Membership, Organization


# ---------------------------------------------------------------- organizations

def get(db: Session, org_id: int) -> Organization | None:
    return db.get(Organization, org_id)


def owned_by(db: Session, user_id: int) -> Organization | None:
    return db.scalar(select(Organization).where(Organization.owner_id == user_id))


def count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Organization))


# ---------------------------------------------------------------- memberships

def membership(db: Session, org_id: int, user_id: int) -> Membership | None:
    return db.scalar(select(Membership).where(Membership.org_id == org_id, Membership.user_id == user_id))


def membership_by_id(db: Session, membership_id: int) -> Membership | None:
    return db.get(Membership, membership_id)


def memberships_of_user(db: Session, user_id: int) -> list[Membership]:
    return list(db.scalars(select(Membership).where(Membership.user_id == user_id)))


def members_of_org(db: Session, org_id: int) -> list[Membership]:
    return list(db.scalars(select(Membership).where(Membership.org_id == org_id).order_by(Membership.joined_at)))


def is_member(db: Session, org_id: int, user_id: int) -> bool:
    return db.scalar(select(Membership.id).where(Membership.org_id == org_id,
                                                 Membership.user_id == user_id)) is not None


# ---------------------------------------------------------------- invitations

def invitation(db: Session, invitation_id: int) -> Invitation | None:
    return db.get(Invitation, invitation_id)


def invitation_by_token(db: Session, token: str) -> Invitation | None:
    return db.scalar(select(Invitation).where(Invitation.token == token))


def invitations_of_org(db: Session, org_id: int) -> list[Invitation]:
    return list(db.scalars(select(Invitation).where(Invitation.org_id == org_id)
                           .order_by(Invitation.created_at.desc())))
