"""FR-11: recommend forms and groups to a volunteer (AI first, backup rules if needed)."""
from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from ..models import Form, Group, User
from ..repositories import form_repo, group_repo
from . import ai_service


@dataclass
class Recommendations:
    provider: str                  # "ai" or "rules"
    model: str | None
    fallback_reason: str | None    # why the backup rules were used (None if the AI answered)
    picks: list[dict]              # [{"type": "form"|"group", "id": 1, "reason": "..."}], best first
    forms: dict[int, Form] = field(default_factory=dict)
    groups: dict[int, Group] = field(default_factory=dict)
    taken: dict[int, int] = field(default_factory=dict)     # spots taken per form
    members: dict[int, int] = field(default_factory=dict)   # members per group


def _profile(user: User) -> dict:
    return {"interests": user.interests or [], "skills": user.skills or [], "city": user.city or ""}


def recommend(db: Session, user: User, limit: int = 6) -> Recommendations:
    # Candidates: open forms the volunteer hasn't applied to, groups they haven't joined
    applied = form_repo.applied_form_ids(db, user.id)
    joined = group_repo.joined_ids(db, user.id)
    forms = {f.id: f for f in form_repo.published(db) if f.id not in applied}
    groups = {g.id: g for g in group_repo.all_groups(db) if g.id not in joined}
    taken = form_repo.taken_counts(db, list(forms))
    members = group_repo.member_counts(db, list(groups))

    # Only what the recommender needs to decide (no personal data, see ai/privacy.py)
    candidates = [{"type": "form", "id": f.id, "title": f.title, "tags": f.tags or [], "location": f.location,
                   "description": f.description,
                   "spots_left": max(f.capacity - taken.get(f.id, 0), 0) if f.capacity else None}
                  for f in forms.values()]
    candidates += [{"type": "group", "id": g.id, "name": g.name, "tags": g.tags or [], "location": "",
                    "description": g.description} for g in groups.values()]

    result = ai_service.recommend(_profile(user), candidates, limit)
    picks = [{"type": i["type"], "id": i["id"], "reason": i["reason"]} for i in result["items"]]
    return Recommendations(provider=result["provider"], model=result.get("model"),
                           fallback_reason=result["fallback_reason"], picks=picks,
                           forms=forms, groups=groups, taken=taken, members=members)
