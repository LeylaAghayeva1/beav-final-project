"""Applications: volunteers apply / edit / withdraw (FR-04), organizations review them (FR-05),
and the volunteer's participation history (FR-10).
"""
from datetime import date

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..core.errors import bad_request, conflict, not_found
from ..models import Submission, User
from ..monitoring import metrics
from ..repositories import form_repo, group_repo
from . import notification_service
from .access import require_membership
from .capacity import allocation_lock
from .form_service import get_or_404


def validate_answers(questions: list[dict], answers: dict) -> tuple[dict, list[dict]]:
    """Check answers against the form's questions. Returns (clean answers, list of field errors)."""
    errors, clean = [], {}
    known = {q["id"] for q in questions}
    for key in answers:
        if key not in known:
            errors.append({"field": f"answers.{key}", "message": "Unknown question"})
    for q in questions:
        qid, value = q["id"], answers.get(q["id"])
        if value is None or value == "" or value == []:
            if q.get("required"):
                errors.append({"field": f"answers.{qid}", "message": f"\"{q['label']}\" is required"})
            continue
        t = q["type"]
        ok = True
        if t in ("short_text", "long_text"):
            ok = isinstance(value, str) and len(value) <= (200 if t == "short_text" else 3000)
            value = value.strip() if ok else value
        elif t == "number":
            ok = isinstance(value, (int, float)) and not isinstance(value, bool)
        elif t == "yes_no":
            ok = isinstance(value, bool)
        elif t == "single_choice":
            ok = isinstance(value, str) and value in q.get("options", [])
        elif t == "multi_choice":
            ok = isinstance(value, list) and all(v in q.get("options", []) for v in value)
        if ok:
            clean[qid] = value
        else:
            errors.append({"field": f"answers.{qid}", "message": f"Invalid answer for \"{q['label']}\""})
    return clean, errors


def _failed(reason: str) -> None:
    """Every failed application is counted for the "Failed applications per minute" metric."""
    metrics.record_submission(False, reason)


# ---------------------------------------------------------------- volunteers

def apply(db: Session, user: User, form_id: int, answers: dict) -> Submission:
    """Apply to a published form. If the form is full, the volunteer goes on the waitlist."""
    f = form_repo.get(db, form_id)
    if not f or f.status == "draft":
        _failed("form not found")
        raise not_found("Form")
    if f.status != "published":
        _failed("form closed")
        raise conflict("Registration for this form is closed.", "FORM_CLOSED")
    existing = form_repo.submission_of(db, f.id, user.id)
    if existing and existing.status != "withdrawn":
        raise conflict("You already applied to this form.", "ALREADY_APPLIED")
    clean, errors = validate_answers(f.questions or [], answers)
    if errors:
        _failed("validation")
        raise bad_request("Please check your answers.", errors)

    # Count spots and save in one protected step (see services/capacity.py)
    with allocation_lock(db, f.id):
        # look again inside the lock: the same volunteer may have sent two requests at once
        existing = form_repo.submission_of(db, f.id, user.id)
        if existing and existing.status != "withdrawn":
            raise conflict("You already applied to this form.", "ALREADY_APPLIED")
        taken = form_repo.taken_counts(db, [f.id]).get(f.id, 0)
        status = "waitlisted" if f.capacity and taken >= f.capacity else "pending"
        if existing:  # re-applying after withdrawing follows the same capacity rule
            existing.answers, existing.status, existing.note = clean, status, ""
            sub = existing
        else:
            sub = Submission(form_id=f.id, volunteer_id=user.id, answers=clean, status=status)
            db.add(sub)
        try:
            db.commit()
        except IntegrityError:  # another server process saved the same (form, volunteer) first
            db.rollback()
            raise conflict("You already applied to this form.", "ALREADY_APPLIED")
    metrics.record_submission(True)
    return sub


def mine(db: Session, user: User) -> list[Submission]:
    return form_repo.submissions_of_volunteer(db, user.id)


def _my_submission(db: Session, user: User, submission_id: int) -> Submission:
    s = form_repo.submission(db, submission_id)
    if not s or s.volunteer_id != user.id:
        raise not_found("Application")
    return s


def edit_mine(db: Session, user: User, submission_id: int, answers: dict) -> Submission:
    s = _my_submission(db, user, submission_id)
    if s.form.status != "published" or s.status in ("withdrawn", "rejected"):
        raise conflict("This application can't be edited anymore.")
    clean, errors = validate_answers(s.form.questions or [], answers)
    if errors:
        _failed("validation")
        raise bad_request("Please check your answers.", errors)
    s.answers = clean
    db.commit()
    return s


def withdraw(db: Session, user: User, submission_id: int) -> Submission:
    s = _my_submission(db, user, submission_id)
    if s.status == "withdrawn":
        raise conflict("Already withdrawn.")
    s.status = "withdrawn"
    db.commit()
    return s


def history(db: Session, user: User) -> dict:
    """FR-10: numbers + upcoming events + events already done (accepted applications only)."""
    subs = form_repo.submissions_of_volunteer(db, user.id)
    today = date.today()
    accepted = [s for s in subs if s.status == "accepted"]
    past = [s for s in accepted if s.form.event_date and s.form.event_date < today]
    upcoming = [s for s in accepted if not s.form.event_date or s.form.event_date >= today]
    return {
        "stats": {"applications": len([s for s in subs if s.status != "withdrawn"]), "accepted": len(accepted),
                  "events_attended": len(past), "groups": group_repo.count_memberships_of(db, user.id)},
        "upcoming": sorted(upcoming, key=lambda s: s.form.event_date or date.max),
        "past": sorted(past, key=lambda s: s.form.event_date, reverse=True),
    }


# ---------------------------------------------------------------- organizations (FR-05)

def list_for_review(db: Session, user: User, form_id: int, status: str):
    f = get_or_404(db, form_id)
    require_membership(db, f.org_id, user, "review")
    return f, form_repo.submissions_of_form(db, f.id, status)


_STATUS_WORDS = {"accepted": "accepted 🎉", "waitlisted": "waitlisted", "rejected": "not accepted this time",
                 "pending": "back in review"}


def review(db: Session, user: User, submission_id: int, status: str, note: str) -> Submission:
    s = form_repo.submission(db, submission_id)
    if not s:
        raise not_found("Application")
    require_membership(db, s.form.org_id, user, "review")
    if s.status == "withdrawn":
        raise conflict("The volunteer withdrew this application.")
    # Same lock as apply(): accepting someone and a new application can't both take the last spot
    with allocation_lock(db, s.form_id):
        db.refresh(s)  # read the latest status inside the lock
        if status == "accepted" and s.status != "accepted" and s.form.capacity:
            others_taking_a_spot = form_repo.taken_counts(db, [s.form_id]).get(s.form_id, 0) - (s.status == "pending")
            if others_taking_a_spot >= s.form.capacity:
                raise conflict("The form is at full capacity. Free a spot first.", "FORM_FULL")
        if s.status != status:
            notification_service.notify(db, s.volunteer_id, "application_status",
                                        f"Your application to \"{s.form.title}\" was {_STATUS_WORDS[status]}",
                                        note, f"/forms/{s.form_id}")
        s.status, s.note = status, note
        db.commit()  # the new status and its notification are saved together
    return s
