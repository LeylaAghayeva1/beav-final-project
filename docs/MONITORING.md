# beav: monitoring

## 1. Metrics, thresholds and why

The single source of truth is `backend/app/monitoring/rules.py`; the Admin page and the alert messages
read from it. An alert fires when the value is **at or above** the threshold, at most once per window.

| Metric | Type | How it is measured | Alert when | Why this threshold |
|---|---|---|---|---|
| **API response time (p95)** | system | Middleware times every `/api/` request; p95 = 95% of requests are this fast or faster | ≥ 1000 ms over 5 min, at least 20 requests | When 1 in 20 requests takes a second or more, pages feel broken; our normal p95 is under 100 ms. |
| **API server error rate (5xx)** | system | Share of `/api/` responses with status ≥ 500 | ≥ 5% over 5 min, at least 20 requests | 5xx errors are our bugs, not user mistakes; more than 1 in 20 means a feature is broken for many people. |
| **Failed applications per minute** | business | Every rejected application (invalid answers, closed or missing form) | ≥ 5 in 1 min | Applications are the core of beav; a few typos are normal, 5 a minute means volunteers are blocked (proposal rule). |
| **AI fallback rate** | AI | Share of AI calls answered by the backup rules | ≥ 25% over 15 min, at least 4 calls | The free model allows 20/min and 50/day; when 1 in 4 answers comes from the backup, the AI is down or out of quota. |
| **AI response time (p95)** | AI | Time of each AI call | ≥ 10 000 ms over 15 min, at least 4 calls | People give up waiting after about 10 seconds, so slower answers make the AI useless even when it works. |

"Waiting for data" on the Admin page means there are fewer samples than the minimum, so we don't alert on
one unlucky request.

Business numbers shown next to the metrics: applications in the last 24 hours and 7 days.

## 2. The alert

Example message (Telegram team chat, admin's bell, Admin page, server log):

```
[ALERT] AI fallback rate = 100% (threshold >= 25%, last 15 min). What to do: docs/RUNBOOK.md#ai-fallback-rate
```

It always contains the **metric**, its **value**, the **threshold**, the **time window** and a link to the
**response steps**. The event is also saved in the `security_events` table with the numbers in `detail`.

Where it is sent: `monitoring/events.py` → (1) server log, (2) `security_events` table, (3) in-app
notification for every platform admin, (4) Telegram chat `TELEGRAM_ALERT_CHAT_ID` if set.

## 3. Live demo

Backend running with `DEV_MODE=true` in `backend/.env` (it is off by default) and demo data, then in a second terminal:

| Command | What really happens | Alert |
|---|---|---|
| `python scripts/trigger_alert.py submissions` | 5 real applications with empty required answers | Failed applications ≥ 5 |
| `python scripts/trigger_alert.py errors` | Real requests to a demo route that crashes (500) until the rate passes 5% | API server error rate ≥ 5% |
| `python scripts/trigger_alert.py ai` | The real AI service calls an unreachable address 4 times, so the backup answers | AI fallback rate ≥ 25% |

Show it: Admin page → "Live metrics" turns red (ALERT), the bell shows the alert, and the Telegram group receives it.
The `/api/v1/dev/*` demo routes exist only when `DEV_MODE=true` and only for the admin.

## 4. Security rules (from the proposal)

| What | Trigger | Level |
|---|---|---|
| Duplicate registration | Telegram ID already linked to another account | WARNING |
| Failed logins | 5 failures for one account in 15 min → account locked 15 min, user notified | ALERT |
| Invalid invitations | 5 expired/revoked/unknown uses in 10 min | WARNING |
| Telegram failures | 3 failed deliveries in a row | ALERT (logged only, the bot itself is failing) |
| Backend health | 3 failed `/api/v1/health` checks in a row (`scripts/healthcheck_monitor.py`) | ALERT |
