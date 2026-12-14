"""DEV_MODE-only routes for the live monitoring demo.

Protected twice: the router is only added when DEV_MODE=true (app/main.py), and every request
checks DEV_MODE again (deps.dev_mode_only), so they fail closed. They also require the admin.

They make the REAL code paths fail on purpose, so the real metrics cross their
thresholds and the real alert is sent. Used by scripts/trigger_alert.py.

    POST /api/v1/dev/server-error   -> a real unhandled error (500), counted by the middleware
    POST /api/v1/dev/ai-outage      -> runs the real AI service against an unreachable address,
                                       so the AI fails, the backup rules answer, and the fallback is counted
"""
from fastapi import APIRouter, Depends, Query

from ...ai.client import OpenRouterClient
from ...core.errors import success
from ...models import User
from ...services import ai_service
from ..deps import admin_user, dev_mode_only

router = APIRouter(prefix="/dev", tags=["dev (demo only)"], dependencies=[Depends(dev_mode_only)])

_SAMPLE_PROFILE = {"interests": ["environment"], "skills": ["english"], "city": "Baku"}
_SAMPLE_CANDIDATES = [{"type": "form", "id": 1, "title": "Beach cleanup", "tags": ["environment"],
                       "location": "Baku", "description": "Clean the beach"}]


@router.post("/server-error")
def server_error(_: User = Depends(admin_user)):
    raise RuntimeError("Demo: deliberate server error for the monitoring demo")


@router.post("/ai-outage")
def ai_outage(calls: int = Query(4, ge=1, le=20), _: User = Depends(admin_user)):
    # Port 9 on localhost has nothing listening, so every call fails quickly like a real outage.
    broken = OpenRouterClient(api_key="demo-key", base_url="http://127.0.0.1:9/api/v1", model="demo",
                              timeout_seconds=2)
    providers = [ai_service.recommend(_SAMPLE_PROFILE, _SAMPLE_CANDIDATES, client=broken)["provider"]
                 for _ in range(calls)]
    return success({"calls": calls, "answered_by": providers},
                   f"{calls} AI calls failed and were answered by the backup rules.")
