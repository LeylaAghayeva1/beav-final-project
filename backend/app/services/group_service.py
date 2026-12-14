"""Community groups: organizations manage them (FR-07); volunteers discover, join and chat (FR-08)."""
from sqlalchemy.orm import Session

from ..core.errors import conflict, not_found
from ..models import Group, GroupMember, Message, User
from ..repositories import activity_repo, group_repo, organization_repo
from . import notification_service
from .access import require_membership
from .pagination import Page, paginate


def get_or_404(db: Session, group_id: int) -> Group:
    g = group_repo.get(db, group_id)
    if not g:
        raise not_found("Group")
    return g


def access(db: Session, g: Group, user: User) -> tuple[bool, bool]:
    """(is a member of the group, is staff of the group's organization)."""
    joined = group_repo.member_row(db, g.id, user.id) is not None
    staff = organization_repo.is_member(db, g.org_id, user.id)
    return joined, staff


def members_count(db: Session, g: Group) -> int:
    return group_repo.member_counts(db, [g.id]).get(g.id, 0)


# ---------------------------------------------------------------- read

def discover(db: Session, user: User, q: str, joined_only: bool, page: int, per_page: int) -> Page:
    mine = group_repo.joined_ids(db, user.id)
    result = paginate(group_repo.search(db, q, mine if joined_only else None), page, per_page)
    result.extra = {"counts": group_repo.member_counts(db, [g.id for g in result.items]), "mine": mine}
    return result


def for_org(db: Session, user: User, org_id: int) -> tuple[list[Group], dict[int, int]]:
    require_membership(db, org_id, user)
    rows = group_repo.of_org(db, org_id)
    return rows, group_repo.member_counts(db, [g.id for g in rows])


def mine(db: Session, user: User) -> tuple[list[Group], dict[int, int]]:
    rows = group_repo.search(db, only_ids=group_repo.joined_ids(db, user.id))
    return rows, group_repo.member_counts(db, [g.id for g in rows])


# ---------------------------------------------------------------- manage (organizations)

def create(db: Session, user: User, org_id: int, fields: dict) -> Group:
    require_membership(db, org_id, user, "manage_groups")
    g = Group(org_id=org_id, **fields)
    db.add(g)
    db.commit()
    db.refresh(g)
    return g


def update(db: Session, user: User, group_id: int, fields: dict) -> Group:
    g = get_or_404(db, group_id)
    require_membership(db, g.org_id, user, "manage_groups")
    for k, v in fields.items():
        setattr(g, k, v)
    db.commit()
    return g


def delete(db: Session, user: User, group_id: int) -> None:
    g = get_or_404(db, group_id)
    require_membership(db, g.org_id, user, "manage_groups")
    db.delete(g)
    db.commit()


# ---------------------------------------------------------------- join / leave

def join(db: Session, user: User, group_id: int) -> Group:
    g = get_or_404(db, group_id)
    if group_repo.member_row(db, g.id, user.id):
        raise conflict("You are already in this group.")
    db.add(GroupMember(group_id=g.id, user_id=user.id))
    db.commit()
    return g


def leave(db: Session, user: User, group_id: int) -> Group:
    g = get_or_404(db, group_id)
    row = group_repo.member_row(db, g.id, user.id)
    if not row:
        raise conflict("You are not in this group.")
    db.delete(row)
    db.commit()
    return g


# ---------------------------------------------------------------- chat

def _chat_group(db: Session, user: User, group_id: int) -> Group:
    g = get_or_404(db, group_id)
    joined, staff = access(db, g, user)
    if not (joined or staff):
        raise not_found("Group chat")  # join first; we don't expose the conversation
    return g


def messages(db: Session, user: User, group_id: int, after_id: int) -> list[Message]:
    return group_repo.messages(db, _chat_group(db, user, group_id).id, after_id)


def post_message(db: Session, user: User, group_id: int, body: str) -> Message:
    g = _chat_group(db, user, group_id)
    m = Message(group_id=g.id, user_id=user.id, body=body.strip())
    db.add(m)
    # FR-13: tell the other members, but only once until they read it (no spam)
    link = f"/groups/{g.id}"
    recipients = group_repo.member_ids(db, g.id, except_user=user.id)
    already_told = activity_repo.users_with_unread_link(db, link, recipients)
    for uid in recipients:
        if uid not in already_told:
            notification_service.notify(db, uid, "group_activity", f"New messages in {g.name}",
                                        f"{user.display_name}: {m.body[:80]}", link)
    db.commit()  # the message and its notifications are saved together
    return m
