"""HTTP routes: forms (FR-03) and browsing them (FR-04)."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import success
from ...models import User
from ...schemas.form import FormCreate, FormStatus, FormUpdate
from ...services import form_service
from ...services.pagination import Page
from .. import serializers as S
from ..deps import admin_user, verified_user

router = APIRouter(tags=["forms"])


def _manage_list(result: Page):
    """Forms list for organizations/admin: each form with taken spots and number of applications."""
    taken, apps = result.extra["taken"], result.extra["applications"]
    data = [{**S.form(f, taken.get(f.id, 0), full=False), "submissions": apps.get(f.id, 0)} for f in result.items]
    return success(data, f"{result.total} form(s) found.", meta=result.meta)


# ---------------------------------------------------------------- browse (volunteers)

@router.get("/forms")
def browse_forms(
    q: str = "", tag: str = "", org_id: int | None = None,
    page: int = Query(1, ge=1, description="Page number, starts at 1"),
    perPage: int = Query(12, ge=1, le=100, description="Forms per page (1-100)"),
    user: User = Depends(verified_user), db: Session = Depends(get_db),
):
    """Published forms that volunteers can apply to."""
    result = form_service.browse(db, user, q, tag, org_id, page, perPage)
    taken, mine = result.extra["taken"], result.extra["mine"]
    data = [S.form(f, taken.get(f.id, 0), mine.get(f.id, ""), full=False) for f in result.items]
    return success(data, f"{result.total} form(s) found.", meta=result.meta)


@router.get("/forms/tags")
def popular_tags(_: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(form_service.popular_tags(db))


@router.get("/forms/{form_id}")
def get_form(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    f, taken, mine, is_member = form_service.get_for_viewer(db, user, form_id)
    data = S.form(f, taken, mine.status if mine else "")
    data["my_submission"] = S.submission(mine) if mine else None
    data["can_manage"] = is_member
    return success(data, "Form retrieved successfully.")


# ---------------------------------------------------------------- manage (organizations, admin)

@router.get("/organizations/{org_id}/forms")
def org_forms(
    org_id: int,
    page: int = Query(1, ge=1, description="Page number, starts at 1"),
    perPage: int = Query(50, ge=1, le=100, description="Forms per page (1-100)"),
    status: FormStatus | None = Query(None, description="Filter: draft, published or closed"),
    user: User = Depends(verified_user), db: Session = Depends(get_db),
):
    """All forms of one organization (prototype's "list my forms"), with pagination and status filter."""
    return _manage_list(form_service.list_for_org(db, user, org_id, status, page, perPage))


@router.get("/admin/forms")
def admin_all_forms(
    page: int = Query(1, ge=1, description="Page number, starts at 1"),
    perPage: int = Query(10, ge=1, le=100, description="Forms per page (1-100)"),
    status: FormStatus | None = Query(None, description="Filter: draft, published or closed"),
    _: User = Depends(admin_user), db: Session = Depends(get_db),
):
    """Prototype's admin view: every form on the platform."""
    return _manage_list(form_service.list_all(db, status, page, perPage))


@router.post("/organizations/{org_id}/forms", status_code=201)
def create_form(org_id: int, body: FormCreate, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    f = form_service.create(db, user, org_id, body)
    msg = "Form saved as draft." if f.status == "draft" else "Form created successfully."
    return success(S.form(f, 0), msg, status_code=201)


@router.put("/forms/{form_id}")
def update_form(form_id: int, body: FormUpdate, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    f = form_service.update(db, user, form_id, body)
    return success(S.form(f, form_service.taken(db, f)), "Form updated successfully.")


@router.post("/forms/{form_id}/publish")
def publish_form(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    f = form_service.publish(db, user, form_id)
    return success(S.form(f, form_service.taken(db, f)), "Form published. Volunteers can see it now.")


@router.post("/forms/{form_id}/close")
def close_form(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    f = form_service.close(db, user, form_id)
    return success(S.form(f, form_service.taken(db, f)), "Form closed.")


@router.delete("/forms/{form_id}")
def delete_form(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    form_service.delete(db, user, form_id)
    return success(None, "Form deleted successfully.")
