"""Analytics dashboard numbers (FR-06).

Privacy (FR-14): everything here is aggregated (counts, percentages). No names and
no individual answers. Interests/skills only appear when 2+ applicants share them.
"""
from collections import Counter
from datetime import timedelta

from sqlalchemy.orm import Session

from ..core.database import utcnow
from ..core.errors import not_found
from ..models import User
from ..repositories import form_repo, group_repo
from .access import require_membership

MIN_GROUP_SIZE = 2


def shared_counts(values: list[list[str]], top: int = 8) -> list[dict]:
    """Labels shared by at least MIN_GROUP_SIZE people, most common first."""
    c = Counter(v for vs in values for v in set(vs or []))
    return [{"label": k, "count": n} for k, n in c.most_common() if n >= MIN_GROUP_SIZE][:top]


def question_stats(questions: list[dict], answers: list[dict]) -> list[dict]:
    """Per question: how many answered, and option counts / number range."""
    out = []
    for q in questions:
        values = [a.get(q["id"]) for a in answers if a.get(q["id"]) not in (None, "", [])]
        item = {"id": q["id"], "label": q["label"], "type": q["type"], "answered": len(values)}
        if q["type"] in ("single_choice", "multi_choice"):
            c = Counter()
            for v in values:
                c.update(v if isinstance(v, list) else [v])
            item["options"] = [{"label": o, "count": c.get(o, 0)} for o in q.get("options", [])]
        elif q["type"] == "yes_no":
            item["options"] = [{"label": "Yes", "count": sum(1 for v in values if v is True)},
                               {"label": "No", "count": sum(1 for v in values if v is False)}]
        elif q["type"] == "number":
            nums = [float(v) for v in values if isinstance(v, (int, float))]
            item["number"] = ({"min": min(nums), "max": max(nums), "avg": round(sum(nums) / len(nums), 1)}
                              if nums else None)
        out.append(item)
    return out


def org_dashboard(db: Session, user: User, org_id: int) -> dict:
    require_membership(db, org_id, user, "view_analytics")
    forms = form_repo.of_org(db, org_id)
    subs = form_repo.submissions_of_forms(db, [f.id for f in forms])
    live = [s for s in subs if s.status != "withdrawn"]

    by_status = Counter(s.status for s in subs)
    since = utcnow() - timedelta(days=29)
    daily = Counter(s.created_at.date().isoformat() for s in subs if s.created_at >= since)
    days = [(since + timedelta(days=i)).date().isoformat() for i in range(30)]

    groups = group_repo.of_org(db, org_id)
    members = group_repo.member_counts(db, [g.id for g in groups])

    per_form = []
    for f in forms:
        fs = [s for s in live if s.form_id == f.id]
        accepted = sum(1 for s in fs if s.status == "accepted")
        per_form.append({"id": f.id, "title": f.title, "status": f.status, "applications": len(fs),
                         "accepted": accepted, "capacity": f.capacity,
                         "fill_rate": round(accepted / f.capacity * 100) if f.capacity else None})
    per_form.sort(key=lambda r: -r["applications"])

    applicants = {s.volunteer_id: s.volunteer for s in live}
    decided = by_status.get("accepted", 0) + by_status.get("rejected", 0)
    return {
        "totals": {
            "forms": len(forms),
            "published_forms": sum(1 for f in forms if f.status == "published"),
            "applications": len(live),
            "unique_volunteers": len(applicants),
            "accepted": by_status.get("accepted", 0),
            "acceptance_rate": round(by_status.get("accepted", 0) / decided * 100) if decided else None,
            "groups": len(groups),
            "group_members": sum(members.values()),
        },
        "forms_by_status": dict(Counter(f.status for f in forms)),
        "applications_by_status": dict(by_status),
        "applications_per_day": [{"date": d, "count": daily.get(d, 0)} for d in days],
        "per_form": per_form,
        "groups": [{"id": g.id, "name": g.name, "members": members.get(g.id, 0)} for g in groups],
        "top_interests": shared_counts([u.interests for u in applicants.values()]),
        "top_skills": shared_counts([u.skills for u in applicants.values()]),
    }


def form_stats(db: Session, user: User, form_id: int):
    f = form_repo.get(db, form_id)
    if not f:
        raise not_found("Form")
    require_membership(db, f.org_id, user, "view_analytics")
    subs = form_repo.submissions_of_form(db, f.id, include_withdrawn=False)
    return f, {
        "applications": len(subs),
        "by_status": dict(Counter(s.status for s in subs)),
        "questions": question_stats(f.questions or [], [s.answers or {} for s in subs]),
        "top_interests": shared_counts([s.volunteer.interests for s in subs]),
        "top_skills": shared_counts([s.volunteer.skills for s in subs]),
    }
