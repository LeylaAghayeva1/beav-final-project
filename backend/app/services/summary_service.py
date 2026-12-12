"""FR-12: AI summary of a form's answers, saved so it can be shown again and exported as PDF."""
from sqlalchemy.orm import Session

from ..core.errors import not_found
from ..exports import summary_pdf
from ..models import AiSummary, Form, User
from ..repositories import activity_repo, form_repo
from . import ai_service
from .access import require_membership
from .analytics_service import question_stats, shared_counts


def _form_for_staff(db: Session, user: User, form_id: int) -> Form:
    f = form_repo.get(db, form_id)
    if not f:
        raise not_found("Form")
    require_membership(db, f.org_id, user, "view_analytics")
    return f


def create(db: Session, user: User, form_id: int) -> AiSummary:
    f = _form_for_staff(db, user, form_id)
    live = form_repo.submissions_of_form(db, f.id, include_withdrawn=False)
    by_status: dict[str, int] = {}
    for s in live:
        by_status[s.status] = by_status.get(s.status, 0) + 1
    # Only long free-text answers go to the AI. Short text questions are things like "Full name"
    # or "Phone number" in the prototype forms, so they are never sent (FR-14).
    long_text_questions = [q for q in f.questions or [] if q["type"] == "long_text"]
    text_answers = {q["label"]: [s.answers[q["id"]] for s in live if s.answers.get(q["id"])]
                    for q in long_text_questions}
    content = ai_service.summarize(
        {"title": f.title, "description": f.description, "capacity": f.capacity},
        question_stats(f.questions or [], [s.answers or {} for s in live]),
        {label: answers for label, answers in text_answers.items() if answers},
        shared_counts([s.volunteer.interests for s in live]),
        shared_counts([s.volunteer.skills for s in live]),
        by_status,
    )
    row = AiSummary(form_id=f.id, provider=content["provider"], content=content)
    db.add(row)
    db.commit()
    return row


def latest(db: Session, user: User, form_id: int) -> AiSummary | None:
    _form_for_staff(db, user, form_id)
    return activity_repo.latest_summary(db, form_id)


def pdf(db: Session, user: User, form_id: int) -> tuple[bytes, str]:
    """(PDF bytes, file name)."""
    f = _form_for_staff(db, user, form_id)
    row = activity_repo.latest_summary(db, form_id)
    if not row:
        raise not_found("Summary (generate one first)")
    data = summary_pdf.build(row.content, f.organization.name, row.created_at.isoformat())
    safe = "".join(c if c.isalnum() else "-" for c in f.title.lower()).strip("-")[:40] or "form"
    return data, f"beav-summary-{safe}.pdf"
