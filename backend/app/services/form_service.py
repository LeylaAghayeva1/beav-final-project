"""Registration forms (FR-03) and browsing them (FR-04).

Form life cycle:  draft -> published -> closed (-> published again = reopen).
Applicants are notified when a published form changes or closes (FR-13).
"""
from sqlalchemy.orm import Session

from ..core.errors import ApiError, bad_request, conflict, not_found
from ..models import Form, User
from ..repositories import form_repo, organization_repo
from ..schemas.form import FormCreate, FormUpdate
from . import notification_service
from .access import require_membership
from .pagination import Page, paginate


def form_missing(form_id) -> ApiError:
    # Same message as the prototype, for both "doesn't exist" and "not yours" (404, not 403: FR-14)
    return ApiError(404, "NOT_FOUND", f"Form with id '{form_id}' was not found.")


def get_or_404(db: Session, form_id: int) -> Form:
    f = form_repo.get(db, form_id)
    if not f:
        raise form_missing(form_id)
    return f


def manageable(db: Session, form_id: int, user: User, permission: str = "manage_forms") -> Form:
    """A form the caller may manage, or 404.

    Prototype rule: the platform admin can manage every form; everyone else only the
    forms of organizations they belong to, with the right role (wrong role -> 403).
    """
    f = get_or_404(db, form_id)
    if user.is_platform_admin:
        return f
    if not organization_repo.is_member(db, f.org_id, user.id):
        raise form_missing(form_id)
    require_membership(db, f.org_id, user, permission)
    return f


def taken(db: Session, f: Form) -> int:
    return form_repo.taken_counts(db, [f.id]).get(f.id, 0)


# ---------------------------------------------------------------- browse (volunteers)

def browse(db: Session, user: User, q: str, tag: str, org_id: int | None, page: int, per_page: int) -> Page:
    """Published forms, plus spots taken and my application status for each one on the page."""
    rows = form_repo.published(db, q, org_id)
    if tag:
        rows = [f for f in rows if tag.lower() in (f.tags or [])]
    result = paginate(rows, page, per_page)
    ids = [f.id for f in result.items]
    result.extra = {"taken": form_repo.taken_counts(db, ids), "mine": form_repo.my_statuses(db, user.id, ids)}
    return result


def popular_tags(db: Session, limit: int = 20) -> list[str]:
    counts: dict[str, int] = {}
    for tags in form_repo.published_tags(db):
        for t in tags or []:
            counts[t] = counts.get(t, 0) + 1
    return [t for t, _ in sorted(counts.items(), key=lambda x: (-x[1], x[0]))][:limit]


def get_for_viewer(db: Session, user: User, form_id: int):
    """Published and closed forms are visible to logged-in users; drafts only to their organization.

    Returns (form, taken spots, my submission or None, is the viewer a member of the organization).
    """
    f = get_or_404(db, form_id)
    member = organization_repo.is_member(db, f.org_id, user.id)
    if f.status == "draft" and not (member or user.is_platform_admin):
        raise form_missing(form_id)
    return f, taken(db, f), form_repo.submission_of(db, f.id, user.id), member


# ---------------------------------------------------------------- lists (organizations, admin)

def _with_counts(db: Session, rows: list[Form], page: int, per_page: int) -> Page:
    result = paginate(rows, page, per_page)
    ids = [f.id for f in result.items]
    result.extra = {"taken": form_repo.taken_counts(db, ids), "applications": form_repo.application_counts(db, ids)}
    return result


def list_for_org(db: Session, user: User, org_id: int, status: str | None, page: int, per_page: int) -> Page:
    if not user.is_platform_admin:
        require_membership(db, org_id, user)
    return _with_counts(db, form_repo.of_org(db, org_id, status), page, per_page)


def list_all(db: Session, status: str | None, page: int, per_page: int) -> Page:
    """Prototype's admin view: every form on the platform."""
    return _with_counts(db, form_repo.all_forms(db, status), page, per_page)


# ---------------------------------------------------------------- create / edit / status

def _check_title_is_unique(db: Session, title: str, org_id: int, exclude_id: int | None = None) -> None:
    """409 if this organization already has a form with this title (ignoring capital letters).

    From the prototype (forms_service._check_title_is_unique). exclude_id skips the form being
    updated, so saving a form without changing its title still works.
    """
    if form_repo.title_taken(db, org_id, title, exclude_id):
        raise ApiError(409, "CONFLICT", f"A form titled '{title}' already exists for this organization.")


# Transaction rule in this file: the helpers below only CHANGE things in the session;
# the public functions (update, publish, close) commit ONCE at the end, so a form change and the
# notifications about it are saved together or not at all.

def _notify_applicants(db: Session, f: Form, kind: str, title: str, body: str = "") -> None:
    for s in form_repo.submissions_of_form(db, f.id, include_withdrawn=False):
        notification_service.notify(db, s.volunteer_id, kind, title, body, f"/forms/{f.id}")


def _set_status(db: Session, f: Form, new: str) -> None:
    """Change draft/published/closed and add notifications for applicants (no commit)."""
    old = f.status
    if new == old:
        return
    if new == "published" and not f.questions:
        raise bad_request("Add at least one question before publishing.")
    f.status = new
    if new == "closed" and old == "published":
        _notify_applicants(db, f, "form_closed", f"Registration for \"{f.title}\" is closed")
    elif new == "published" and old == "closed":
        _notify_applicants(db, f, "form_reopened", f"\"{f.title}\" is open again")


def create(db: Session, user: User, org_id: int, body: FormCreate) -> Form:
    # check order from the prototype: token (401) -> body (400) -> access (404/403) -> duplicate (409)
    if not user.is_platform_admin:
        require_membership(db, org_id, user, "manage_forms")
    elif organization_repo.get(db, org_id) is None:
        raise not_found("Organization")
    _check_title_is_unique(db, body.title, org_id)
    f = Form(org_id=org_id, created_by=user.id, status=body.status or "draft", **body.fields())
    db.add(f)
    db.commit()
    db.refresh(f)
    return f


def update(db: Session, user: User, form_id: int, body: FormUpdate) -> Form:
    f = manageable(db, form_id, user)
    if f.status == "closed" and body.status in (None, "closed"):
        raise conflict("Closed forms can't be edited. Reopen it first.")
    _check_title_is_unique(db, body.title, f.org_id, exclude_id=f.id)
    old_question_ids = {q["id"] for q in f.questions or []}
    was_published = f.status == "published"
    for k, v in body.fields().items():
        setattr(f, k, v)
    if body.status:
        _set_status(db, f, body.status)
    if was_published and f.status == "published":
        questions_changed = old_question_ids != {q["id"] for q in f.questions}
        _notify_applicants(db, f, "form_updated", f"\"{f.title}\" was updated",
                           "The questions changed, please review your answers." if questions_changed
                           else "Check the new details (date, place or description).")
    db.commit()
    return f


def publish(db: Session, user: User, form_id: int) -> Form:
    f = manageable(db, form_id, user)
    if f.status == "published":
        raise conflict("This form is already published.")
    _set_status(db, f, "published")
    db.commit()
    return f


def close(db: Session, user: User, form_id: int) -> Form:
    f = manageable(db, form_id, user)
    if f.status != "published":
        raise conflict("Only published forms can be closed.")
    _set_status(db, f, "closed")
    db.commit()
    return f


def delete(db: Session, user: User, form_id: int) -> None:
    f = manageable(db, form_id, user)
    if form_repo.has_submissions(db, f.id):
        raise conflict("This form already has applications. Close it instead of deleting.")
    db.delete(f)
    db.commit()
