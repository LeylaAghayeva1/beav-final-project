import os
import tempfile

# Use a throwaway database and offline settings for every test run
_tmp = tempfile.mkdtemp()
# SQLite by default; set TEST_DATABASE_URL to run the same tests on PostgreSQL, e.g.
# TEST_DATABASE_URL=postgresql+psycopg://beav@127.0.0.1:5432/beavtest pytest -q
os.environ["DATABASE_URL"] = os.getenv("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db"
os.environ["DEV_MODE"] = "true"
os.environ["AI_PROVIDER"] = "rules"          # never call the real AI in tests
os.environ["OPENROUTER_API_KEY"] = ""
os.environ["TELEGRAM_BOT_TOKEN"] = ""
os.environ["TELEGRAM_ALERT_CHAT_ID"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import monitoring  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture()
def client():
    seed(reset=True)  # fresh tables (through the migrations) + demo data
    monitoring.reset_all()
    with TestClient(app) as c:
        yield c


def login(client, username, password="beav1234"):
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['data']['token']}"}


@pytest.fixture(autouse=True)
def fresh_monitoring_counters():
    """Every test starts with empty metric counters, so alerts from one test don't affect another."""
    monitoring.reset_all()
    yield
