"""Monitoring tests: each metric has a threshold, crossing it fires ONE alert whose message
names the metric, its value and the threshold, and the admins get notified."""
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.main import app
from app.models import Notification, SecurityEvent
from app.monitoring import alerts, metrics
from app.monitoring.rules import RULES, RULES_BY_KEY

from .conftest import login

API = "/api/v1"
ADMIN = {"Authorization": "Bearer admin-token"}


def alert_events(kind):
    with SessionLocal() as db:
        return db.query(SecurityEvent).filter(SecurityEvent.kind == kind, SecurityEvent.level == "ALERT").all()


def test_every_rule_has_threshold_reason_and_runbook():
    categories = {r.category for r in RULES}
    assert {"system", "business", "ai"} <= categories and len(RULES) >= 3
    for r in RULES:
        assert r.threshold > 0 and len(r.reason) > 30 and r.runbook


def test_alert_message_has_metric_value_and_threshold():
    msg = alerts.format_message(RULES_BY_KEY["api_error_rate"], 12.5)
    assert "API server error rate (5xx) = 12.5%" in msg and "threshold >= 5%" in msg and "RUNBOOK" in msg


def test_failed_applications_alert_fires_once_and_admin_is_notified(client):
    vol = login(client, "vol_sara")
    for _ in range(7):  # empty answers -> validation error -> failed application
        client.post(f"{API}/forms/103/submissions", headers=vol, json={"answers": {}})
    events = alert_events("submission_errors")
    assert len(events) == 1  # not 3: one alert per window
    assert events[0].detail["value"] >= 5 and events[0].detail["threshold"] == 5
    with SessionLocal() as db:
        assert db.query(Notification).filter(Notification.kind == "monitoring_alert").count() >= 1


def test_server_error_rate_alert_through_real_requests(client):
    quiet = TestClient(app, raise_server_exceptions=False)
    for _ in range(18):
        assert quiet.get(f"{API}/health").status_code == 200
    for _ in range(4):  # 4 of 22 requests fail = 18% (>= 5%)
        assert quiet.post(f"{API}/dev/server-error", headers=ADMIN).status_code == 500
    value, samples = metrics.value_of("api_error_rate")
    assert samples >= 20 and value >= 5
    assert len(alert_events("api_error_rate")) == 1


def test_ai_outage_raises_fallback_rate_alert(client):
    r = client.post(f"{API}/dev/ai-outage?calls=4", headers=ADMIN)
    assert r.status_code == 200 and set(r.json()["data"]["answered_by"]) == {"rules"}
    assert metrics.value_of("ai_fallback_rate")[0] == 100.0
    assert len(alert_events("ai_fallback_rate")) == 1


def test_admin_metrics_endpoint(client):
    data = client.get(f"{API}/admin/metrics", headers=ADMIN).json()["data"]
    keys = {m["key"] for m in data["metrics"]}
    assert {"api_latency_p95", "api_error_rate", "submission_errors", "ai_fallback_rate", "ai_latency_p95"} == keys
    assert all("threshold_label" in m and m["status"] in ("ok", "alert", "waiting") for m in data["metrics"])
    assert data["business"]["applications_last_7_days"] > 0
    assert client.get(f"{API}/admin/metrics", headers=login(client, "vol_aylin")).status_code == 404


def test_database_constraints_reject_bad_values(client):
    import pytest
    from sqlalchemy.exc import IntegrityError

    from app.models import Form
    with SessionLocal() as db:
        db.add(Form(org_id=1, title="Bad status", status="maybe", questions=[]))
        with pytest.raises(IntegrityError):
            db.commit()
