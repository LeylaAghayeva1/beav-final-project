"""HTTP routes: community groups (FR-07, FR-08) and their chat."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import success
from ...models import User
from ...schemas.group import GroupCreate, MessageIn
from ...services import group_service
from .. import serializers as S
from ..deps import verified_user

router = APIRouter(tags=["groups"])


@router.get("/groups")
def discover(q: str = "", joined: bool = False, page: int = Query(1, ge=1), perPage: int = Query(20, ge=1, le=100),
             user: User = Depends(verified_user), db: Session = Depends(get_db)):
    result = group_service.discover(db, user, q, joined, page, perPage)
    counts, mine = result.extra["counts"], result.extra["mine"]
    meta = {k: v for k, v in result.meta.items() if k != "pages"}
    return success([S.group(g, counts.get(g.id, 0), g.id in mine) for g in result.items], meta=meta)


@router.get("/groups/{group_id}")
def get_group(group_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    g = group_service.get_or_404(db, group_id)
    joined, staff = group_service.access(db, g, user)
    data = S.group(g, group_service.members_count(db, g), joined)
    data["can_manage"] = staff
    data["can_chat"] = joined or staff
    return success(data)


@router.get("/me/groups")
def my_groups(user: User = Depends(verified_user), db: Session = Depends(get_db)):
    rows, counts = group_service.mine(db, user)
    return success([S.group(g, counts.get(g.id, 0), True) for g in rows])


# ---------------------------------------------------------------- manage (organizations)

@router.get("/organizations/{org_id}/groups")
def org_groups(org_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    rows, counts = group_service.for_org(db, user, org_id)
    return success([S.group(g, counts.get(g.id, 0)) for g in rows])


@router.post("/organizations/{org_id}/groups", status_code=201)
def create_group(org_id: int, body: GroupCreate, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(S.group(group_service.create(db, user, org_id, body.model_dump()), 0), "Group created.",
                   status_code=201)


@router.put("/groups/{group_id}")
def update_group(group_id: int, body: GroupCreate, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    g = group_service.update(db, user, group_id, body.model_dump())
    return success(S.group(g, group_service.members_count(db, g)), "Group updated.")


@router.delete("/groups/{group_id}")
def delete_group(group_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    group_service.delete(db, user, group_id)
    return success(None, "Group deleted.")


# ---------------------------------------------------------------- join / leave / chat

@router.post("/groups/{group_id}/join")
def join(group_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    g = group_service.join(db, user, group_id)
    return success(S.group(g, group_service.members_count(db, g), True), f"You joined {g.name}.")


@router.post("/groups/{group_id}/leave")
def leave(group_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    g = group_service.leave(db, user, group_id)
    return success(S.group(g, group_service.members_count(db, g), False), f"You left {g.name}.")


@router.get("/groups/{group_id}/messages")
def messages(group_id: int, after_id: int = 0, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success([S.message(m) for m in group_service.messages(db, user, group_id, after_id)])


@router.post("/groups/{group_id}/messages", status_code=201)
def post_message(group_id: int, body: MessageIn, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(S.message(group_service.post_message(db, user, group_id, body.body)), "Sent.", status_code=201)
