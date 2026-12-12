"""Database queries for groups, group members and chat messages."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import Group, GroupMember, Message


# ---------------------------------------------------------------- groups

def get(db: Session, group_id: int) -> Group | None:
    return db.get(Group, group_id)


def search(db: Session, q: str = "", only_ids: set[int] | None = None) -> list[Group]:
    stmt = select(Group)
    if only_ids is not None:
        stmt = stmt.where(Group.id.in_(only_ids or {-1}))
    if q:
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(Group.name.ilike(like), Group.description.ilike(like)))
    return list(db.scalars(stmt.order_by(Group.created_at.desc())))


def of_org(db: Session, org_id: int) -> list[Group]:
    return list(db.scalars(select(Group).where(Group.org_id == org_id).order_by(Group.created_at.desc())))


def all_groups(db: Session) -> list[Group]:
    return list(db.scalars(select(Group)))


def count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Group))


# ---------------------------------------------------------------- members

def member_counts(db: Session, group_ids: list[int]) -> dict[int, int]:
    """{group_id: number of members}."""
    if not group_ids:
        return {}
    return dict(db.execute(select(GroupMember.group_id, func.count()).where(GroupMember.group_id.in_(group_ids))
                           .group_by(GroupMember.group_id)).all())


def joined_ids(db: Session, user_id: int) -> set[int]:
    return set(db.scalars(select(GroupMember.group_id).where(GroupMember.user_id == user_id)))


def member_row(db: Session, group_id: int, user_id: int) -> GroupMember | None:
    return db.scalar(select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user_id))


def member_ids(db: Session, group_id: int, except_user: int | None = None) -> list[int]:
    stmt = select(GroupMember.user_id).where(GroupMember.group_id == group_id)
    if except_user is not None:
        stmt = stmt.where(GroupMember.user_id != except_user)
    return list(db.scalars(stmt))


def count_memberships_of(db: Session, user_id: int) -> int:
    return db.scalar(select(func.count()).select_from(GroupMember).where(GroupMember.user_id == user_id))


# ---------------------------------------------------------------- messages

def messages(db: Session, group_id: int, after_id: int = 0, limit: int = 100) -> list[Message]:
    """Newest `limit` messages, returned oldest first (chat order)."""
    rows = db.scalars(select(Message).where(Message.group_id == group_id, Message.id > after_id)
                      .order_by(Message.id.desc()).limit(limit)).all()
    return list(reversed(rows))
