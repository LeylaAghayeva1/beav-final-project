"""Live monitoring demo: make a real metric cross its threshold so a real alert is sent.

Start the backend first (DEV_MODE=true, demo data loaded), then in another terminal:

    cd backend
    python scripts/trigger_alert.py submissions   # business metric: 5+ failed applications in 1 minute
    python scripts/trigger_alert.py errors        # system metric: server error rate >= 5%
    python scripts/trigger_alert.py ai            # AI metric: fallback rate >= 25%

Where to see the alert:
  - Telegram team chat (if TELEGRAM_BOT_TOKEN and TELEGRAM_ALERT_CHAT_ID are set in backend/.env)
  - the bell of the admin account (log in as admin / beav1234) and the Admin page
  - the backend terminal log ("[ALERT] ...")
"""
import argparse
import sys

import httpx

API = "http://127.0.0.1:8000/api/v1"
ADMIN = {"Authorization": "Bearer admin-token"}  # demo token, works only in DEV_MODE


def login(http: httpx.Client, username: str) -> dict:
    r = http.post(f"{API}/auth/login", json={"username": username, "password": "beav1234"})
    r.raise_for_status()
    return {"Authorization": f"Bearer {r.json()['data']['token']}"}


def failed_applications(http: httpx.Client) -> None:
    volunteer = login(http, "vol_sara")
    for i in range(1, 6):
        # Form 103 has required questions, so empty answers are rejected (a real failed application)
        r = http.post(f"{API}/forms/103/submissions", headers=volunteer, json={"answers": {}})
        print(f"application {i}: HTTP {r.status_code} {r.json()['error']['code']}")


def metric(http: httpx.Client, key: str) -> dict:
    rows = http.get(f"{API}/admin/metrics", headers=ADMIN).json()["data"]["metrics"]
    return next(m for m in rows if m["key"] == key)


def server_errors(http: httpx.Client) -> None:
    for _ in range(20):  # the error rate needs at least 20 requests in the last 5 minutes
        http.get(f"{API}/health")
    for i in range(1, 41):
        # A crash makes the server close the connection, so each failing request uses a new one
        r = httpx.post(f"{API}/dev/server-error", headers=ADMIN, timeout=30)
        print(f"request {i}: HTTP {r.status_code} {r.json()['error']['code']}")
        if metric(http, "api_error_rate")["status"] == "alert":
            break


def ai_outage(http: httpx.Client) -> None:
    r = http.post(f"{API}/dev/ai-outage", params={"calls": 4}, headers=ADMIN)
    print(r.json()["message"])


SCENARIOS = {"submissions": failed_applications, "errors": server_errors, "ai": ai_outage}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenario", choices=SCENARIOS)
    args = parser.parse_args()
    try:
        with httpx.Client(timeout=30) as http:
            SCENARIOS[args.scenario](http)
            key = {"submissions": "submission_errors", "errors": "api_error_rate", "ai": "ai_fallback_rate"}
            row = metric(http, key[args.scenario])
            print(f"\n{row['name']}: value={row['value']} threshold {row['threshold_label']} -> {row['status'].upper()}")
            print("Check the Telegram team chat, the admin's bell and the Admin page.")
    except httpx.ConnectError:
        sys.exit("The backend is not running on http://127.0.0.1:8000 (start it with: uvicorn app.main:app)")


if __name__ == "__main__":
    main()
