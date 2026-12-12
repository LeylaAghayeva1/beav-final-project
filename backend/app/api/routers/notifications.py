"""HTTP routes: in-app notifications (FR-13) and reporting a problem."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import success
from ...models import User
from ...schemas.group import ReportIn
from ...services import admin_service, notification_service
from .. import serializers as S
from ..deps import verified_user

router = APIRouter(tags=["notifications"])


@router.get("/notifications")
def list_notifications(unread: bool = False, limit: int = Query(30, ge=1, le=100),
                       user: User = Depends(verified_user), db: Session = Depends(get_db)):
    rows, unread_count = notification_service.list_for(db, user, unread, limit)
    return success([S.notification(n) for n in rows], meta={"unread": unread_count})


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(S.notification(notification_service.mark_read(db, user, notification_id)))


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(verified_user), db: Session = Depends(get_db)):
    notification_service.mark_all_read(db, user)
    return success(None, "All caught up.")


@router.post("/reports", status_code=201, tags=["reports"])
def create_report(body: ReportIn, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    r = admin_service.create_report(db, user, body.model_dump())
    return success({"id": r.id}, "Thanks. The beav team will look at it.", status_code=201)
