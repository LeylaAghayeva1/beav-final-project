# beav: architecture

## 1. The big picture

```
 Browser (React)                     Backend (FastAPI)                                  Outside services
 ───────────────                     ─────────────────                                  ────────────────
 pages/  ──uses──▶  api/*.js ──HTTP──▶ api/routers ──▶ services ──▶ repositories ──▶ database (SQLite/PostgreSQL)
                                            │              │
                                            │              ├──▶ ai/ ──────────────────────▶ OpenRouter (NVIDIA Nemotron)
                                            │              ├──▶ integrations/telegram ────▶ Telegram Bot API
                                            │              └──▶ monitoring/ (metrics, alerts)
                                            └── monitoring/middleware (measures every request)
```

**Rule of the layers:** each layer only calls the layer below it.

| Layer | Folder | Its one job | It never… |
|---|---|---|---|
| Routes | `app/api/routers/` | Read the HTTP request, call one service, turn the result into JSON | contains business rules or SQL |
| Services | `app/services/` | Business rules ("a full form puts you on the waitlist") | imports FastAPI or builds HTTP responses |
| Repositories | `app/repositories/` | Database queries | decides anything |
| Models | `app/models/` | Table definitions + constraints | contains logic |

Example, "apply to a form": `routers/submissions.py → apply()` reads the body →
`services/submission_service.apply()` checks the form is open, validates answers, picks pending or
waitlisted → `repositories/form_repo` counts taken spots and finds an existing application →
`serializers.submission()` decides which fields go back.

The **Telegram bot** calls the *same services* as the website (`auth_service.link_telegram`,
`invitation_service.accept`), so a rule is written once.

## 2. Components: cohesion and coupling

**High cohesion** = each file does one kind of job. **Low coupling** = files know as little as possible about each other.

| Component | Cohesion (one job) | Coupling (what it depends on) |
|---|---|---|
| `ai/client.py` | Only "send a prompt to OpenRouter, return JSON" | httpx. Knows nothing about forms or volunteers |
| `ai/prompts.py`, `privacy.py`, `validation.py`, `fallback.py` | One each: wording, removing personal data, checking answers, backup rules | Plain dicts, no database, no HTTP |
| `services/ai_service.py` | Only "try AI → check → else backup, record the metric" | The ai/ files + monitoring. Replace the model = change settings, nothing else |
| `monitoring/rules.py` | Only the thresholds and their reasons | Nothing |
| `monitoring/metrics.py` / `alerts.py` | Measuring / deciding to alert | rules + events |
| `integrations/telegram_client.py` | Only sending Telegram messages | settings, httpx |
| `services/*_service.py` | One business area each | repositories, other services through small functions (`require_membership`, `notify`) |
| `repositories/*_repo.py` | Queries for one group of tables | models |
| `frontend/src/api/*.js` | The only place with URLs, one file per area | `client.js` |
| `frontend/src/pages/**` | One screen each | api modules + shared components; pages never import other pages |

What changed after the instructor's feedback:
- Before: route files mixed HTTP, rules and SQL (e.g. `routers/forms.py` was 400 lines); pages wrote
  URLs inline (62 calls in 12 files); `Org.jsx` held 6 screens; `Groups.jsx` imported cards from `Discover.jsx`.
- After: the layers above; `frontend/src/api/` holds every URL; one file per screen; shared cards in `components/cards.jsx`.

## 3. Alternatives we considered

| Decision | Chosen | Alternative | Why |
|---|---|---|---|
| Backend structure | Layered (routes / services / repositories) | Everything in route files (our first version) | Rules are testable without HTTP, the bot reuses them, each file is short |
| AI access | OpenRouter, OpenAI-compatible HTTP API | A provider SDK; running a model ourselves | One plain HTTP call, free model available, change the model by changing one setting; no GPU needed |
| AI model | NVIDIA Nemotron 3.5 Super VL (free) | Paid models | Free (fits a student project), large context, follows JSON instructions well enough with our checks |
| When AI fails | Rule-based backup | Show an error | The page must always work; the backup is also what we measured against |
| Database | SQLAlchemy + SQLite (PostgreSQL by setting) | MongoDB | Our data is relational (users ↔ organizations ↔ forms ↔ applications); constraints protect it |
| Metrics storage | In memory, per server | Prometheus + Grafana | Enough for one server and a live demo; no extra services to install |
| Chat | Polling every 5 s | WebSockets | Simpler, works everywhere; fine for small groups |

## 4. Strengths and trade-offs

**Strengths:** rules in one place and reused by web + bot; AI can fail without breaking anything; privacy
enforced in code (serializers, `ai/privacy.py`, 404 instead of 403); every metric has a written threshold
and response steps; 50 automated tests (on SQLite and PostgreSQL) + 193 Postman assertions.

**Trade-offs:** in-memory metrics reset on restart and are per server; chat polling sends more
requests than WebSockets; the free AI tier is limited to 50 requests/day and may log prompts (we send
no personal data); SQLite is single-writer (PostgreSQL is one setting away).

## 5. Reliability rules

**Who commits.** A service function that changes data commits **once**, at the end. Helpers only
change things in the session. `notification_service.notify()` never commits: the in-app notification is
saved in the same transaction as the change it describes (both saved, or neither). Telegram is an
outside service, so its message is queued and sent only **after** the commit succeeds (dropped on
rollback); if Telegram fails, the change and the in-app notification stay saved and monitoring counts the
failure. Monitoring events use their own short session on purpose: an alert must be saved even when the
request that caused it fails.

**The last spot on a form.** "Count taken spots" and "save the application" run inside
`services/capacity.py: allocation_lock()`: a lock per form inside the process plus, on PostgreSQL,
`SELECT … FOR UPDATE` on the form row. Accepting an application uses the same lock. Guarantee: SQLite is
safe with one backend process (our setup); several processes or servers need PostgreSQL (tested).
The database's `UNIQUE(form_id, volunteer_id)` still stops double applications in every case.

**Schema changes.** Alembic migrations (`backend/migrations/`) create and upgrade the tables;
`init_db()` runs them on start. Seeding demo data is a separate step.

**Demo features fail closed.** `DEV_MODE` is false unless set to true. Demo tokens, simulated Telegram
verification and `/api/v1/dev/*` are checked on every request.

## 6. Database design

Tables and keys (all `id` columns are primary keys; FK = foreign key):

| Table | Important columns | Constraints |
|---|---|---|
| `users` | username, password_hash, account_type, telegram_id, verified_at, interests, skills | username UNIQUE, telegram_id UNIQUE, CHECK account_type ∈ {volunteer, organization} |
| `auth_sessions` | token_hash (PK), user_id FK, expires_at | ON DELETE CASCADE |
| `organizations` | name, owner_id FK | |
| `memberships` | org_id FK, user_id FK, role | UNIQUE(org_id, user_id), CHECK role ∈ {owner, manager, reviewer} |
| `invitations` | org_id FK, token, role, status, expires_at | token UNIQUE, CHECK role, CHECK status |
| `forms` | org_id FK, title, event_date, capacity, status, tags, questions (JSON) | CHECK status ∈ {draft, published, closed}, CHECK capacity 1-10000 |
| `submissions` | form_id FK, volunteer_id FK, answers (JSON), status, note | UNIQUE(form_id, volunteer_id), CHECK status |
| `groups`, `group_members`, `messages` | org_id / group_id / user_id FKs | UNIQUE(group_id, user_id) |
| `notifications` | user_id FK, kind, title, link, read | |
| `ai_summaries` | form_id FK, provider, content (JSON) | |
| `security_events` | level, kind, message, detail | CHECK level ∈ {INFO, WARNING, ALERT} |
| `reports` | reporter_id FK, target_type, reason, status | CHECK target_type, CHECK status |

Deleting an organization deletes its forms, applications and groups (ON DELETE CASCADE).
