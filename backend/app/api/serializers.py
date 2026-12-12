"""Turn database rows into JSON-friendly dicts (what the API sends back).

Only the API layer uses this file. Services return database objects; routes
call these functions to decide which fields the client may see.

Privacy (FR-14): `public_user` and `applicant` never include Telegram IDs or
password data. Only the account owner sees their own private fields.
"""
from datetime import datetime

from ..core.config import settings
from ..core.permissions import permissions_for
from ..integrations.telegram_client import bot_link
from ..models import (AiSummary, Form, Group, Invitation, Membership, Message, Notification, Organization, Report,
                      SecurityEvent, Submission, User)


def iso(dt: datetime | None) -> str | None:
    return dt.isoformat() + "Z" if dt else None


def me(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "account_type": user.account_type,
        "is_platform_admin": user.is_platform_admin,
        "is_verified": user.is_verified,
        "telegram_username": user.telegram_username,
        "bio": user.bio,
        "city": user.city,
        "interests": user.interests or [],
        "skills": user.skills or [],
        "created_at": iso(user.created_at),
    }


def public_user(user: User) -> dict:
    return {"id": user.id, "username": user.username, "display_name": user.display_name}


def applicant(user: User) -> dict:
    """What organizations may see about an applicant (only what helps them review)."""
    return {
        **public_user(user),
        "city": user.city,
        "bio": user.bio,
        "interests": user.interests or [],
        "skills": user.skills or [],
    }


def org(o: Organization, role: str | None = None) -> dict:
    data = {"id": o.id, "name": o.name, "description": o.description, "created_at": iso(o.created_at)}
    if role:
        data["my_role"] = role
    return data


def form(f: Form, taken: int | None = None, my_status: str | None = None, full: bool = True) -> dict:
    data = {
        "id": f.id,
        "org_id": f.org_id,
        "org_name": f.organization.name if f.organization else None,
        "title": f.title,
        "description": f.description,
        "location": f.location,
        "event_date": f.event_date.isoformat() if f.event_date else None,
        "capacity": f.capacity,
        "status": f.status,
        "tags": f.tags or [],
        "created_at": iso(f.created_at),
        "updated_at": iso(f.updated_at),
    }
    if full:
        data["questions"] = f.questions or []
    if taken is not None:
        data["taken"] = taken
        data["spots_left"] = max(f.capacity - taken, 0) if f.capacity else None
    if my_status is not None:
        data["my_status"] = my_status
    return data


def submission(s: Submission, with_form: bool = False, with_applicant: bool = False) -> dict:
    data = {
        "id": s.id,
        "form_id": s.form_id,
        "answers": s.answers or {},
        "status": s.status,
        "note": s.note,
        "created_at": iso(s.created_at),
        "updated_at": iso(s.updated_at),
    }
    if with_form:
        data["form"] = form(s.form, full=False)
    if with_applicant:
        data["applicant"] = applicant(s.volunteer)
    return data


def group(g: Group, members: int = 0, joined: bool | None = None) -> dict:
    data = {
        "id": g.id,
        "org_id": g.org_id,
        "org_name": g.organization.name if g.organization else None,
        "name": g.name,
        "description": g.description,
        "tags": g.tags or [],
        "members": members,
        "created_at": iso(g.created_at),
    }
    if joined is not None:
        data["joined"] = joined
    return data


def message(m: Message) -> dict:
    return {"id": m.id, "group_id": m.group_id, "author": public_user(m.user), "body": m.body,
            "created_at": iso(m.created_at)}


def notification(n: Notification) -> dict:
    return {"id": n.id, "kind": n.kind, "title": n.title, "body": n.body, "link": n.link, "read": n.read,
            "created_at": iso(n.created_at)}


def invite_link(token: str) -> str:
    return f"{settings.frontend_url}/invite/{token}"


def org_with_role(m: Membership) -> dict:
    """An organization as seen by one of its members: their role, permissions and member count."""
    o = m.organization
    return {**org(o, m.role), "permissions": permissions_for(m.role), "members": len(o.memberships)}


def member(m: Membership) -> dict:
    return {**public_user(m.user), "membership_id": m.id, "role": m.role, "joined_at": iso(m.joined_at)}


def invitation(inv: Invitation) -> dict:
    return {
        "id": inv.id, "role": inv.role, "status": inv.status,
        "link": invite_link(inv.token),
        "telegram_link": bot_link(f"inv_{inv.token}"),
        "created_at": iso(inv.created_at), "expires_at": iso(inv.expires_at),
    }


def public_invitation(inv: Invitation) -> dict:
    """What anyone with the link may see (no private data)."""
    return {"organization": {"id": inv.org_id, "name": inv.organization.name,
                             "description": inv.organization.description},
            "role": inv.role, "expires_at": iso(inv.expires_at), "telegram_link": bot_link(f"inv_{inv.token}")}


def ai_summary(row: AiSummary) -> dict:
    return {**row.content, "id": row.id, "created_at": iso(row.created_at)}


def event(e: SecurityEvent) -> dict:
    return {"id": e.id, "level": e.level, "kind": e.kind, "message": e.message, "detail": e.detail,
            "created_at": iso(e.created_at)}


def admin_user_row(u: User) -> dict:
    return {**public_user(u), "account_type": u.account_type, "is_verified": u.is_verified,
            "is_suspended": u.is_suspended, "is_platform_admin": u.is_platform_admin, "created_at": iso(u.created_at)}


def report(r: Report) -> dict:
    return {"id": r.id, "reporter": public_user(r.reporter), "target_type": r.target_type, "target_id": r.target_id,
            "reason": r.reason, "status": r.status, "created_at": iso(r.created_at)}
