# beav: runbook (what to do when an alert fires)

Every alert message links to one section below. First step is always the same: open the **Admin page**
(log in as `admin`) and look at "Live metrics" and "Monitoring events" to see the value and when it started.

---

## API response time (p95)

**Alert:** `API response time (p95) = … ms (threshold >= 1000 ms, last 5 min)`

1. Check the backend terminal: which requests are slow (uvicorn logs each request)?
2. Is it only AI pages (recommendations, summary)? Those wait for OpenRouter → see *AI response time*.
3. Is the database file locked or very large? Restart the backend; on SQLite, avoid running two backends on one file.
4. If many users: move to PostgreSQL (`DATABASE_URL`) and run uvicorn with more workers.
5. Watch the metric go back under 1000 ms; write what happened in the team chat.

## API server error rate

**Alert:** `API server error rate (5xx) = …% (threshold >= 5%, last 5 min)`

1. Read the backend terminal: every 500 has a full traceback ("Unexpected error on POST /api/v1/…").
2. Find the endpoint that fails most and reproduce it (Swagger at http://127.0.0.1:8000/docs).
3. If it started after a code change, roll back to the previous commit and restart.
4. If it is the database (e.g. "no such table" or "no such column"), run `alembic upgrade head` in `backend/` (keeps data). Only on a demo machine use `python -m app.seed --reset` (deletes everything).
5. Add a test that reproduces the bug before fixing it (`backend/tests/`).

## Failed applications

**Alert:** `Failed applications per minute = … failures (threshold >= 5 failures, last 1 min)`

1. Open Admin → Monitoring events: `detail.last_reason` says why (`validation`, `form closed`, `form not found`).
2. **validation:** open the form in the website: is a required question confusing or impossible (e.g. a choice question with wrong options)? Fix the form.
3. **form closed / not found:** a closed or deleted form is still shared somewhere; reopen it or share the right link.
4. If the failures come from one account very fast, it may be a script or abuse: suspend the user on the Admin page.
5. Check that volunteers can apply again (apply with a test volunteer).

## AI fallback rate

**Alert:** `AI fallback rate = …% (threshold >= 25%, last 15 min)`

Users still get answers (from the backup rules), so this is not an outage of beav.

1. Backend log: `AI recommendations failed (reason)`. The reason tells you what to do:
   - `rate_limited`: free limit reached (20/min, 50/day). Wait, or add $10 credit on OpenRouter (1000/day), or set `AI_PROVIDER=rules` for today.
   - `auth`: the key is wrong or deleted → create a new key, update `OPENROUTER_API_KEY` in `backend/.env`, restart.
   - `timeout` / `network` / `http_error` / `provider_error`: OpenRouter or the model is having problems → check https://status.openrouter.ai, try again later, or choose another free model in `AI_MODEL`.
   - `invalid_output` / `bad_json`: the model's answers break our rules → check the prompt in `backend/app/ai/prompts.py`; never loosen the checks.
2. After fixing, call Discover once and check that the response says `provider: ai`.

## AI response time (p95)

**Alert:** `AI response time (p95) = … ms (threshold >= 10000 ms, last 15 min)`

1. Check that `AI_REASONING_EFFORT=low` in `backend/.env` (more thinking = slower).
2. Check OpenRouter status; free models are slower when busy.
3. If it stays slow: lower `AI_TIMEOUT_SECONDS` (users get the backup rules sooner) or pick a faster model.

---

## Security events

| Event | What to do |
|---|---|
| Multiple failed logins | The account is locked for 15 minutes automatically and the owner was notified. If it repeats from many accounts, it is an attack: consider suspending accounts or blocking the source. |
| Duplicate registration | Someone tried to verify a second account with the same Telegram. Usually harmless; if repeated, suspend the new account. |
| Invalid invitations | Old or guessed links are being used. Revoke pending invitations in the organization's Members tab and send new links. |
| Telegram failures | Check `TELEGRAM_BOT_TOKEN` and the internet connection; restart the backend. |
| Backend may be down | The health check failed 3 times: restart `uvicorn app.main:app`; read the last lines of the log for the cause. |
