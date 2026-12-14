# Code review fixes (12 December 2026)

What we changed after the external code review ("BEAV — Code Review and Remediation Brief"),
in the brief's priority order. The architecture and all features were kept; the API answers are the
same (the only visible difference: demo features now need `DEV_MODE=true`).

Tests for every fix: `backend/tests/test_hardening.py` (20 tests; one runs only on PostgreSQL).

| # | Problem | Fix | Proof |
|---|---|---|---|
| F-01 | Demo features (demo tokens, simulated Telegram, `/api/v1/dev/*`) were ON when `DEV_MODE` was missing | Default is now **false** (fails closed). The dev routes are added only when true **and** check it on every request. `.env.example` says `DEV_MODE=false`; README tells developers to set `true` locally | Tests: unset → false; false → demo token 401, dev routes 404 / not registered, simulate-verify 404; true → demo still works |
| F-02 | The privacy helper did not remove names, but the docs said names were never sent | Payloads are built from **allowlists** (`ai/privacy.py`: `PROFILE_FIELDS`, `CANDIDATE_FIELDS`). Volunteers' free-text answers are **not sent by default** (`AI_SEND_FREE_TEXT=false`); if switched on, any answer that looks identifying is **dropped**, not "cleaned". Long numbers (Telegram IDs) are now caught. Logs keep only the failure reason. Docs state the limits honestly | Tests inspect the **exact outgoing request** (fake provider): no names, usernames, Telegram IDs, phones, emails, handles, links, Azerbaijani/Russian self-introductions; end-to-end summary of form 106 contains no applicant identity |
| F-03 | Two people could take the last spot at the same moment | `services/capacity.py: allocation_lock()`: per-form lock in the process + `SELECT … FOR UPDATE` on PostgreSQL, around "count spots → save". Duplicate check repeated inside the lock; a duplicate that still slips through (several processes) becomes `409 ALREADY_APPLIED` instead of a 500. Accepting an application uses the same lock | 6 volunteers apply at the same instant to a 1-spot form → exactly 1 `pending`, 5 `waitlisted` (the test fails if the lock is removed). On PostgreSQL the row lock alone also passes (fails without `FOR UPDATE`). Re-apply after withdrawal, unlimited forms, double click are tested |
| F-04 | A change was committed before its notifications; Telegram was sent from inside the service | `notify()` no longer commits: the change and its in-app notifications are saved in **one** commit. Telegram messages are queued and sent only after a successful commit, dropped on rollback, and a Telegram error never undoes the change | Tests: notification failure → whole review rolled back, no Telegram sent; Telegram failure → change and in-app notification kept; closing a form saves status + every applicant's notification together |
| F-05 | No migrations; `create_all()` cannot change existing tables | **Alembic** added (`backend/migrations/`, initial migration `0001`). `init_db()` runs `upgrade head` on start; databases created before migrations are recognised and stamped, keeping their data. `seed --reset` is separate and also drops the version table | Tests: fresh database from migrations equals the models (no differences); old database keeps its data after upgrade; running twice is safe. `alembic check` → "No new upgrade operations detected" |

## Commands and results

| Command (from the folder shown) | Result |
|---|---|
| `backend/`: `python -m pytest -q` | **49 passed, 1 skipped** (the skipped one is PostgreSQL-only) |
| `backend/`: `TEST_DATABASE_URL=postgresql+psycopg://…/beavtest python -m pytest -q` (PostgreSQL 16) | **50 passed** |
| `frontend/`: `npm ci && npm run build` | build succeeded |
| project root: `npx newman run docs/postman_collection.json` (backend with `DEV_MODE=true`) | 72 requests, 193 assertions, **0 failed** |

## Known limits (not fixed on purpose)

- **Free-text privacy** when `AI_SEND_FREE_TEXT=true` is a cautious filter, not guaranteed anonymization.
- **SQLite + several backend processes:** the in-process lock doesn't reach other processes; use PostgreSQL for that (tested).
- **Telegram delivery** is best effort (no retry queue). The in-app notification is the reliable copy. A durable outbox would be the next step if Telegram delivery must be guaranteed.
- **Monitoring metrics** live in memory: one process, reset on restart (documented in `docs/MONITORING.md`).
- **`npm audit`** reports 5 issues in the development tools (Vite 5 dev server). They affect `npm run dev`, not the built site; fixing them needs a Vite major upgrade, outside this review.
