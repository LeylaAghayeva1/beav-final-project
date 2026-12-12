"""HTTP routes: analytics dashboard (FR-06), AI recommendations (FR-11), AI summary + PDF (FR-12)."""
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.errors import success
from ...models import User
from ...services import analytics_service, recommendation_service, summary_service
from .. import serializers as S
from ..deps import verified_user

router = APIRouter()


# ---------------------------------------------------------------- analytics

@router.get("/organizations/{org_id}/analytics", tags=["analytics"])
def org_analytics(org_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(analytics_service.org_dashboard(db, user, org_id))


@router.get("/forms/{form_id}/analytics", tags=["analytics"])
def form_analytics(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    f, stats = analytics_service.form_stats(db, user, form_id)
    return success({"form": S.form(f, full=False), **stats})


# ---------------------------------------------------------------- AI recommendations

@router.get("/me/recommendations", tags=["ai"])
def recommendations(user: User = Depends(verified_user), db: Session = Depends(get_db)):
    r = recommendation_service.recommend(db, user)
    items = []
    for pick in r.picks:
        if pick["type"] == "form":
            f = r.forms[pick["id"]]
            items.append({"type": "form", **S.form(f, r.taken.get(f.id, 0), full=False), "reason": pick["reason"]})
        else:
            g = r.groups[pick["id"]]
            items.append({"type": "group", **S.group(g, r.members.get(g.id, 0)), "reason": pick["reason"]})
    return success(items, meta={"provider": r.provider, "model": r.model, "fallback_reason": r.fallback_reason})


# ---------------------------------------------------------------- AI summary

@router.post("/forms/{form_id}/ai-summary", status_code=201, tags=["ai"])
def create_summary(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    return success(S.ai_summary(summary_service.create(db, user, form_id)), "Summary ready.", status_code=201)


@router.get("/forms/{form_id}/ai-summary", tags=["ai"])
def latest_summary(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    row = summary_service.latest(db, user, form_id)
    return success(S.ai_summary(row) if row else None)


@router.get("/forms/{form_id}/ai-summary.pdf", tags=["ai"])
def summary_pdf(form_id: int, user: User = Depends(verified_user), db: Session = Depends(get_db)):
    data, filename = summary_service.pdf(db, user, form_id)
    return Response(data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})
