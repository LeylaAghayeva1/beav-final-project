"""HTTP routes for platform administrators: overview, monitoring metrics + events, users, reports."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import not_found, success
from ...models import User
from ...services import admin_service
from .. import serializers as S
from ..deps import admin_user

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/overview")
def overview(_: User = Depends(admin_user), db: Session = Depends(get_db)):
    return success(admin_service.overview(db))


@router.get("/metrics")
def metrics(_: User = Depends(admin_user), db: Session = Depends(get_db)):
    """Live monitoring metrics: value, threshold, reason and status for each one."""
    return success(admin_service.monitoring_snapshot(db))


@router.get("/events")
def events(level: str = "", limit: int = Query(50, ge=1, le=200), _: User = Depends(admin_user),
           db: Session = Depends(get_db)):
    return success([S.event(e) for e in admin_service.events(db, level, limit)])


@router.get("/users")
def users(q: str = "", _: User = Depends(admin_user), db: Session = Depends(get_db)):
    return success([S.admin_user_row(u) for u in admin_service.users(db, q)])


@router.post("/users/{user_id}/{action}")
def suspend(user_id: int, action: str, me: User = Depends(admin_user), db: Session = Depends(get_db)):
    if action not in ("suspend", "unsuspend"):
        raise not_found("Action")
    u = admin_service.set_suspended(db, me, user_id, action == "suspend")
    return success({"id": u.id, "is_suspended": u.is_suspended}, f"User {action}ed.")


@router.get("/reports")
def reports(status: str = "open", _: User = Depends(admin_user), db: Session = Depends(get_db)):
    return success([S.report(r) for r in admin_service.reports(db, status)])


@router.post("/reports/{report_id}/resolve")
def resolve_report(report_id: int, _: User = Depends(admin_user), db: Session = Depends(get_db)):
    r = admin_service.resolve_report(db, report_id)
    return success({"id": r.id, "status": r.status}, "Report resolved.")
