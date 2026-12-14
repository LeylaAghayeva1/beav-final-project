"""Regression tests for the code-review fixes (docs/REVIEW_FIXES.md):

F-01  DEV_MODE fails closed
F-02  only allowlisted, minimized data is sent to the AI provider
F-03  concurrent applications can't take more spots than the form has
F-04  a change and its notifications are saved together; Telegram is sent only after commit
F-05  the database schema comes from Alembic migrations and upgrades keep existing data
"""
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text

from app.ai.client import OpenRouterClient
from app.core import config
from app.core.database import SessionLocal
from app.main import app
from app.models import Form, Notification, Submission
from app.repositories import form_repo, user_repo
from app.services import ai_service, notification_service, submission_service

from .conftest import login

API = "/api/v1"
BACKEND = Path(__file__).resolve().parent.parent


# ======================================================================== F-01 DEV_MODE

def test_dev_mode_is_off_when_the_variable_is_missing(monkeypatch):
    monkeypatch.delenv("DEV_MODE", raising=False)
    assert config.Settings().dev_mode is False
    monkeypatch.setenv("DEV_MODE", "true")
    assert config.Settings().dev_mode is True
    monkeypatch.setenv("DEV_MODE", "false")
    assert config.Settings().dev_mode is False


def test_dev_routes_are_not_even_registered_without_dev_mode():
    """A fresh process with DEV_MODE=false: the /dev routes must not exist at all.
    (The "variable missing" case is covered above; here we set false explicitly so a developer's
    local backend/.env with DEV_MODE=true can't change the result.)"""
    env = {**os.environ, "DEV_MODE": "false"}
    code = "from app.main import app; print(any('/dev/' in p for p in app.openapi()['paths']))"
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True)
    assert out.stdout.strip().endswith("False"), out.stderr


def test_dev_mode_false_rejects_demo_tokens_and_demo_routes(client, monkeypatch):
    admin = login(client, "admin")  # a real password login still works
    monkeypatch.setattr(config.settings, "dev_mode", False)
    r = client.get(f"{API}/auth/me", headers={"Authorization": "Bearer admin-token"})
    assert r.status_code == 401
    assert client.post(f"{API}/dev/ai-outage", headers=admin).status_code == 404
    assert client.post(f"{API}/dev/server-error", headers=admin).status_code == 404
    new = client.post(f"{API}/auth/register", json={"username": "prod_user", "display_name": "Prod",
                                                    "password": "password1", "account_type": "volunteer"}).json()
    h = {"Authorization": f"Bearer {new['data']['token']}"}
    assert new["data"]["verification"]["dev_mode"] is False
    assert client.post(f"{API}/auth/telegram/dev-verify", headers=h, json={"telegram_id": "5550001"}).status_code == 404


def test_dev_mode_true_keeps_the_demo_working(client):
    assert client.get(f"{API}/auth/me", headers={"Authorization": "Bearer admin-token"}).status_code == 200
    assert client.post(f"{API}/dev/ai-outage?calls=1", headers={"Authorization": "Bearer admin-token"}).status_code == 200


# ======================================================================== F-02 AI privacy

def recording_client(answer: dict):
    """Fake OpenRouter that records exactly what we send out."""
    sent = []

    def handler(request: httpx.Request):
        sent.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(answer)}}]})

    return OpenRouterClient(api_key="k", base_url="https://x.test", model="m",
                            transport=httpx.MockTransport(handler)), sent


def outbound_text(sent) -> str:
    return " ".join(m["content"] for body in sent for m in body["messages"])


IDENTIFIERS = ["Aylin", "vol_aylin", "900000011", "+994 50 123 45 67", "aylin@mail.az", "@aylin_k",
               "https://instagram.com/aylin", "Mənim adım", "Меня зовут"]


def test_recommendation_payload_contains_only_allowlisted_fields():
    profile = {"interests": ["animals"], "skills": ["english"], "city": "Baku", "display_name": "Aylin",
               "username": "vol_aylin", "telegram_id": "900000011", "bio": "call +994 50 123 45 67", "id": 7}
    candidates = [{"type": "form", "id": 1, "title": "Dog walkers", "tags": ["animals"], "location": "Baku",
                   "description": "Contact the organizer at boss@shelter.az or +994 55 765 43 21",
                   "org_secret": "should not be sent", "spots_left": 3}]
    client, sent = recording_client({"items": [{"type": "form", "id": 1, "reason": "You like animals."}]})
    assert ai_service.recommend(profile, candidates, client=client)["provider"] == "ai"

    user_message = sent[0]["messages"][1]["content"]
    sent_profile = json.loads(user_message.split("Volunteer profile:\n")[1].split("\n\n")[0])
    sent_candidates = json.loads(user_message.split("Candidates:\n")[1].split("\n\n")[0])
    assert set(sent_profile) == {"interests", "skills", "city"}
    assert set(sent_candidates[0]) == {"type", "id", "title", "tags", "location", "spots_left", "description"}
    text_out = outbound_text(sent)
    for value in ["Aylin", "vol_aylin", "900000011", "+994", "boss@shelter.az", "should not be sent"]:
        assert value not in text_out


FREE_TEXT = {"Why do you want to join?": [
    "I love the sea and want to keep it clean.",                  # safe
    "I'm Aylin, write me at aylin@mail.az",                       # name + email
    "Call me +994 50 123 45 67 or @aylin_k",                      # phone + handle
    "My telegram id is 900000011",                                # Telegram-like number
    "Mənim adım Aylin, dənizi sevirəm",                           # Azerbaijani self-introduction
    "Меня зовут Сара, люблю животных",                            # Russian self-introduction
    "I will come with Murad from my university",                  # name inside a sentence
    "see https://instagram.com/aylin for my photos",              # link
]}


def _summary(client, monkeypatch, send_free_text: bool):
    monkeypatch.setattr(config.settings, "ai_send_free_text", send_free_text)
    answer = {"overview": "Most volunteers like the morning shift and many care about the sea.",
              "preferences": [], "highlights": [], "suggestions": ["Plan the morning shift."]}
    ai, sent = recording_client(answer)
    result = ai_service.summarize({"title": "Beach", "description": "", "capacity": 10}, [], FREE_TEXT,
                                  [], [], {"pending": 8}, client=ai)
    return result, outbound_text(sent)


def test_free_text_is_not_sent_by_default(monkeypatch):
    result, out = _summary(None, monkeypatch, send_free_text=False)
    assert result["provider"] == "ai"
    for answer in FREE_TEXT["Why do you want to join?"]:
        assert answer not in out
    assert "not shared for privacy" in out


def test_when_free_text_is_on_only_answers_without_identifiers_are_sent(monkeypatch):
    _, out = _summary(None, monkeypatch, send_free_text=True)
    assert "I love the sea and want to keep it clean." in out
    for value in IDENTIFIERS + ["Murad", "Сара"]:
        assert value not in out, value


def test_real_summary_endpoint_sends_no_applicant_names(client, monkeypatch):
    """End to end: the real form 106 data, captured at the network boundary."""
    ai, sent = recording_client({"overview": "Most applicants prefer the morning shift at the beach.",
                                 "preferences": [], "highlights": [], "suggestions": []})
    monkeypatch.setattr(ai_service, "default_client", lambda: ai)
    owner = login(client, "greenbaku")
    assert client.post(f"{API}/forms/106/ai-summary", headers=owner).json()["data"]["provider"] == "ai"
    out = outbound_text(sent)
    with SessionLocal() as db:
        applicants = [s.volunteer for s in form_repo.submissions_of_form(db, 106)]
    assert applicants
    for v in applicants:
        assert v.username not in out and v.display_name not in out and (v.telegram_id or "x") not in out


def test_ai_failure_logs_only_the_reason(caplog):
    def handler(request):
        return httpx.Response(200, json={"error": {"message": "echo: I'm Aylin +994501234567"}})
    ai = OpenRouterClient(api_key="k", base_url="https://x.test", model="m", transport=httpx.MockTransport(handler))
    ai_service.recommend({"interests": []}, [{"type": "form", "id": 1, "title": "t", "tags": []}], client=ai)
    assert "provider_error" in caplog.text and "Aylin" not in caplog.text and "994" not in caplog.text


# ======================================================================== F-03 capacity

def _new_form(capacity: int | None) -> int:
    with SessionLocal() as db:
        f = Form(org_id=1, title=f"Race test {time.time()}", status="published", capacity=capacity, tags=[],
                 questions=[{"id": "q1", "label": "Shift", "type": "short_text", "required": False, "options": []}])
        db.add(f)
        db.commit()
        return f.id


def _apply_in_threads(form_id: int, usernames: list[str]) -> list[str]:
    """Each volunteer applies at the same moment, each with its own database session (like real requests)."""
    start = threading.Barrier(len(usernames))
    results: list[str] = []

    def worker(username):
        with SessionLocal() as db:
            user = user_repo.by_username(db, username)
            start.wait()
            results.append(submission_service.apply(db, user, form_id, {}).status)

    threads = [threading.Thread(target=worker, args=(u,)) for u in usernames]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


@pytest.fixture()
def slow_counting(monkeypatch):
    """Make "count taken spots" slow, so without the lock every request would read the same number."""
    real = form_repo.taken_counts

    def slow(db, ids):
        result = real(db, ids)
        time.sleep(0.05)
        return result
    monkeypatch.setattr(form_repo, "taken_counts", slow)


VOLUNTEERS = ["vol_nigar", "vol_elvin", "vol_kamran", "vol_aysel", "vol_rashad", "vol_gunel"]


def test_concurrent_applications_cannot_overfill_the_last_spot(client, slow_counting):
    form_id = _new_form(capacity=1)
    statuses = _apply_in_threads(form_id, VOLUNTEERS)
    assert sorted(statuses) == ["pending"] + ["waitlisted"] * (len(VOLUNTEERS) - 1)
    with SessionLocal() as db:
        assert form_repo.taken_counts(db, [form_id]).get(form_id, 0) == 1


def test_unlimited_form_accepts_everyone_concurrently(client, slow_counting):
    form_id = _new_form(capacity=None)
    assert _apply_in_threads(form_id, VOLUNTEERS) == ["pending"] * len(VOLUNTEERS)


def test_reapplying_after_withdrawal_follows_the_capacity_rule(client):
    form_id = _new_form(capacity=1)
    a, b = login(client, "vol_nigar"), login(client, "vol_elvin")
    first = client.post(f"{API}/forms/{form_id}/submissions", headers=a, json={"answers": {}}).json()["data"]
    assert first["status"] == "pending"
    client.post(f"{API}/submissions/{first['id']}/withdraw", headers=a)
    assert client.post(f"{API}/forms/{form_id}/submissions", headers=b, json={"answers": {}}).json()["data"]["status"] == "pending"
    again = client.post(f"{API}/forms/{form_id}/submissions", headers=a, json={"answers": {}}).json()["data"]
    assert again["id"] == first["id"] and again["status"] == "waitlisted"
    dup = client.post(f"{API}/forms/{form_id}/submissions", headers=a, json={"answers": {}})
    assert dup.json()["error"]["code"] == "ALREADY_APPLIED"


def test_same_volunteer_double_click_creates_one_application(client, slow_counting):
    form_id = _new_form(capacity=5)
    start = threading.Barrier(2)
    outcomes = []

    def worker():
        with SessionLocal() as db:
            user = user_repo.by_username(db, "vol_nigar")
            start.wait()
            try:
                outcomes.append(submission_service.apply(db, user, form_id, {}).status)
            except Exception as exc:  # noqa: BLE001
                outcomes.append(getattr(exc, "code", repr(exc)))
    threads = [threading.Thread(target=worker) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(outcomes) == ["ALREADY_APPLIED", "pending"]


# ======================================================================== F-04 transactions

@pytest.fixture()
def telegram_outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(notification_service.telegram_client, "send_async", lambda chat, text: sent.append(text))
    return sent


def test_status_change_and_notification_are_saved_together_and_telegram_follows(client, telegram_outbox):
    owner = login(client, "greenbaku")
    with SessionLocal() as db:
        sub = form_repo.submissions_of_form(db, 106, status="pending")[0]
    r = client.patch(f"{API}/submissions/{sub.id}", headers=owner, json={"status": "accepted", "note": ""})
    assert r.status_code == 200
    with SessionLocal() as db:
        assert db.get(Submission, sub.id).status == "accepted"
        assert db.query(Notification).filter(Notification.user_id == sub.volunteer_id,
                                             Notification.kind == "application_status").count() >= 1
    assert any("accepted" in t for t in telegram_outbox)  # sent after the commit


def test_failing_notification_rolls_back_the_status_change(client, monkeypatch, telegram_outbox):
    def broken_notify(*args, **kwargs):
        raise RuntimeError("notification table unavailable")
    monkeypatch.setattr(notification_service, "notify", broken_notify)
    owner = login(client, "greenbaku")
    with SessionLocal() as db:
        sub = form_repo.submissions_of_form(db, 106, status="pending")[0]
    quiet = TestClient(app, raise_server_exceptions=False)
    r = quiet.patch(f"{API}/submissions/{sub.id}", headers=owner, json={"status": "accepted", "note": ""})
    assert r.status_code == 500
    with SessionLocal() as db:
        assert db.get(Submission, sub.id).status == "pending"  # nothing half-saved
    assert telegram_outbox == []  # nobody was told about a change that didn't happen


def test_telegram_failure_does_not_undo_the_change(client, monkeypatch):
    def telegram_down(chat, text):
        raise ConnectionError("Telegram is down")
    monkeypatch.setattr(notification_service.telegram_client, "send_async", telegram_down)
    owner = login(client, "greenbaku")
    with SessionLocal() as db:
        sub = form_repo.submissions_of_form(db, 106, status="pending")[0]
    r = client.patch(f"{API}/submissions/{sub.id}", headers=owner, json={"status": "rejected", "note": ""})
    assert r.status_code == 200
    with SessionLocal() as db:
        assert db.get(Submission, sub.id).status == "rejected"
        assert db.query(Notification).filter(Notification.user_id == sub.volunteer_id).count() >= 1


def test_closing_a_form_saves_status_and_all_applicant_notifications_in_one_commit(client, telegram_outbox):
    owner = login(client, "greenbaku")
    assert client.post(f"{API}/forms/106/close", headers=owner).status_code == 200
    with SessionLocal() as db:
        applicants = {s.volunteer_id for s in form_repo.submissions_of_form(db, 106, include_withdrawn=False)}
        notified = {n.user_id for n in db.query(Notification).filter(Notification.kind == "form_closed")}
    assert applicants and applicants == notified


# ======================================================================== F-05 migrations

def _run_init_db(url: str) -> None:
    code = "from app.core.database import init_db; init_db()"
    env = {**os.environ, "DATABASE_URL": url}
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr


def test_fresh_database_is_created_by_migrations_and_matches_the_models(tmp_path):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    from app.core.database import Base

    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    _run_init_db(url)
    engine = create_engine(url)
    with engine.connect() as conn:
        assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar() == "0001"
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
    assert diff == []  # the migration creates exactly what the models describe


def test_old_database_without_migrations_is_adopted_and_keeps_its_data(tmp_path):
    from app.core.database import Base

    url = f"sqlite:///{tmp_path / 'old.db'}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)  # how databases were created before migrations existed
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO users (username, display_name, password_hash, account_type, "
                          "is_platform_admin, is_suspended, bio, city, interests, skills, created_at) VALUES "
                          "('keep_me', 'Keep', 'x', 'volunteer', 0, 0, '', '', '[]', '[]', '2026-01-01')"))
    _run_init_db(url)
    _run_init_db(url)  # running it again changes nothing
    with engine.connect() as conn:
        assert conn.execute(text("SELECT username FROM users")).scalar() == "keep_me"
        assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar() == "0001"
    assert "users" in inspect(engine).get_table_names()


@pytest.mark.skipif(not os.environ["DATABASE_URL"].startswith("postgresql"),
                    reason="SELECT ... FOR UPDATE only exists on PostgreSQL")
def test_postgres_row_lock_alone_prevents_overfill(client, slow_counting, monkeypatch):
    """Simulates several server processes: the in-process lock is switched off, only the
    database row lock protects the last spot."""
    from app.services import capacity
    monkeypatch.setattr(capacity, "_lock_for", lambda form_id: threading.Lock())  # a new lock each time = no lock
    form_id = _new_form(capacity=1)
    statuses = _apply_in_threads(form_id, VOLUNTEERS)
    assert sorted(statuses) == ["pending"] + ["waitlisted"] * (len(VOLUNTEERS) - 1)
