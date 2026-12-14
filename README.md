# beav · volunteer together

beav is a volunteer registration platform. **Organizations** create registration forms, review
applications, run community groups and see analytics. **Volunteers** find opportunities, apply,
join groups and follow their history. Every account is verified through a **Telegram bot**, and
**AI** recommends opportunities and summarizes form responses (exportable as a PDF).

CSCI 3509 Intro to Software Engineering, ADA University · Team 14 (Nuray Aghayeva, Leyla Aghayeva)

beav is built on our Assignment 2 prototype, [api-prototype](https://github.com/LeylaAghayeva1/api-prototype).
Its error handling, token auth, validation rules, duplicate-title check, mock forms (101-105),
greeting page and Postman collection are part of this project now (see section 6 and
[CONTRIBUTORS.md](CONTRIBUTORS.md)).

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite, React Router, TanStack Query (response caching) |
| Backend | Python, FastAPI, in layers: routes → services → repositories → database |
| Database | SQLAlchemy, SQLite by default, PostgreSQL with one setting; keys, unique and check constraints |
| AI | **NVIDIA Nemotron 3.5 Super VL (free)** through the OpenRouter API, with checked output and a rule-based backup |
| Monitoring | 5 metrics with thresholds (system, business, AI) + security rules; alerts to Telegram and the admin's bell |
| Testing | pytest (50 tests, SQLite and PostgreSQL), Postman / Newman (72 requests, 193 assertions), AI evaluation script |

**Documents:** [Use cases](docs/USE_CASES.md) · [Architecture](docs/ARCHITECTURE.md) · [AI feature](docs/AI.md) ·
[Monitoring](docs/MONITORING.md) · [Runbook (what to do when an alert fires)](docs/RUNBOOK.md) ·
[AI-use disclosure](docs/AI_DISCLOSURE.md) · [API](docs/API.md)

---

## 1. Run it on your computer

You need **Python 3.10+**, **Node.js 18+** and Git. First, get the code:

```bash
git clone https://github.com/LeylaAghayeva1/beav-final-project.git
```

```bash
cd beav-final-project
```

Then open two terminal windows, both in the `beav-final-project` folder.

**Terminal 1: backend (API)**

```bash
cd backend
```

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
cp .env.example .env
```

Switch on the demo features (demo tokens, "simulate Telegram", live alert demo). They are **off by
default** so a real server can't run them by accident:

```bash
sed -i '' 's/^DEV_MODE=false/DEV_MODE=true/' .env
```

(On Linux use `sed -i` without the `''`.) Then open `backend/.env` and paste your OpenRouter key after
`OPENROUTER_API_KEY=` (see section 2). Without a key everything still works: the AI features use the backup rules.

```bash
python -m app.seed --reset
```

```bash
uvicorn app.main:app --reload
```

The API now runs at http://127.0.0.1:8000 (interactive docs: http://127.0.0.1:8000/docs).

**Terminal 2: frontend (website)**

```bash
cd frontend
```

```bash
npm install
```

```bash
npm run dev
```

Open **http://localhost:5173**. The website forwards every `/api` request to the backend, so both must be running.

### Demo accounts (password for all: `beav1234`)

| Username | What it is |
|---|---|
| `vol_aylin`, `vol_murad`, `vol_sara` | Volunteers with applications, groups and history |
| `vol_new` | Volunteer who is **not verified yet** (try the Telegram step) |
| `greenbaku` | Owner of "Green Baku" (forms, groups, analytics) · prototype's User A |
| `helpganja` | Owner of "Help Ganja" · prototype's User B |
| `pawshelter` | Owner of "Paws Shelter" |
| `reviewer_lala` | Reviewer in Green Baku (can review, can't edit forms) |
| `admin` | Platform administrator (Admin page with live metrics) |
| `bakureads`, `caspiansports` | Owners of "Baku Reads" and "Caspian Youth Sports" |
| `vol_nigar`, `vol_elvin`, … (18 more) | Extra volunteers with applications spread over the last 30 days |

`python -m app.seed --reset` deletes everything and recreates this demo data. The tables themselves are
created by the database migrations (section 2c), which the backend also runs on every start.

For API testing, the prototype's tokens work only while `DEV_MODE=true` is set in `backend/.env`:
`Bearer user-a-token` (greenbaku), `Bearer user-b-token` (helpganja), `Bearer admin-token` (admin).
The greeting page is at http://127.0.0.1:8000/api/v1/greeting.

---

## 2. Settings (`backend/.env`)

`backend/.env` holds your settings and secret keys. It is listed in `.gitignore`, so it is **never
committed**. `backend/.env.example` shows every setting with comments.

**AI: NVIDIA Nemotron through OpenRouter.**

1. Create a free account at [openrouter.ai](https://openrouter.ai).
2. Open **Keys → Create Key** and copy the key (it starts with `sk-or-`).
3. In `backend/.env` set `OPENROUTER_API_KEY=sk-or-...` (keep `AI_PROVIDER=openrouter` and
   `AI_MODEL=nvidia/nemotron-3.5-super-vl:free`).
4. Restart the backend. The first log line says `AI: OpenRouter, model nvidia/nemotron-3.5-super-vl:free`.

The key is read only by the backend. The website calls our API, and our API calls OpenRouter, so the
key never reaches the browser. Free models allow about 20 requests per minute and 50 per day
(1000 per day after buying $10 of credit), and the free endpoint may log prompts, so beav sends no
names, phone numbers or emails (see [docs/AI.md](docs/AI.md)). If the AI is slow, out of quota or
answers badly, beav uses its backup rules and the page still works.

**Telegram bot (optional).** Real verification and alerts on your phone. Step by step: section 2b.

**Database.** SQLite by default (the file `backend/beav.db`); nothing to install.

**PostgreSQL (optional).** Set `DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/beav`.
Tables are created automatically on start. Use PostgreSQL if you run more than one backend process:
the "last spot" protection then works across processes (see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).

### 2a. Setting up the AI key, step by step (and checking it works)

All commands run in the `backend` folder with the venv active (`cd backend`, then
`source .venv/bin/activate`; you should see `(.venv)` at the start of the line).

**1. Get a key.** On [openrouter.ai](https://openrouter.ai): Keys → Create Key. It starts with `sk-or-`.

**2. Create the settings file** (skip if `backend/.env` exists):

```bash
cp .env.example .env
```

**3. Save the key in `.env`.** Paste the key when asked (it stays hidden) and press Enter:

```bash
python - <<'PY'
import getpass, pathlib, re
key = getpass.getpass('Paste your OpenRouter key, then press Enter: ').strip()
p = pathlib.Path('.env')
p.write_text(re.sub(r'^OPENROUTER_API_KEY=.*$', 'OPENROUTER_API_KEY=' + key, p.read_text(), flags=re.M))
print('Saved. Starts with', key[:6], '| length', len(key))
PY
```

Or edit it with `nano .env`: put the key right after `OPENROUTER_API_KEY=` on the same line, no spaces
or quotes. Save with Ctrl+O, then Enter, then exit with Ctrl+X.

**4. Check that the backend can read it:**

```bash
python -c "from app.core.config import settings as s; print('provider:', s.ai_provider, '| key found:', bool(s.openrouter_api_key), '| AI on:', s.ai_enabled)"
```

You want: `provider: openrouter | key found: True | AI on: True`.

**5. Test the key with one real request:**

```bash
python -c "from app.services.ai_service import default_client; print(default_client().chat_json('Answer with JSON only.', 'Return {\"ok\": true}').data)"
```

You want: `{'ok': True}`.

**6. Restart the backend.** `.env` is only read at start (`--reload` doesn't watch it): Ctrl+C, then
`uvicorn app.main:app --reload`. The first line must say `AI: OpenRouter, model nvidia/nemotron-3.5-super-vl:free`.

**7. Check on the website.** As `vol_aylin`, open Discover: "✨ AI picks (NVIDIA Nemotron)" means the AI
answered; "Picked from your interests" means the backup rules answered.

| What you see | Why | Fix |
|---|---|---|
| `provider: local` | An old `.env` from an earlier version | Set `AI_PROVIDER=openrouter` or recreate `.env` from `.env.example` |
| `key found: False` | The key isn't on the `OPENROUTER_API_KEY=` line | Do step 3 again; `grep -c "^OPENROUTER_API_KEY=sk-or" .env` should print `1` |
| `.env.txt` instead of `.env` | TextEdit added `.txt` | `mv .env.txt .env` |
| Step 5 ends with `auth` | Wrong or deleted key | Create a new key |
| Step 5 ends with `rate_limited` | Free limit used (20/min, 50/day) | Wait, or try tomorrow |
| Step 5 ends with `timeout` / `network` | No internet or OpenRouter slow | Try again |
| Key works, site still says "Picked from your interests" | Backend not restarted | Step 6 |

Other places that show who answered: `meta.provider` (`ai`/`rules`) and `meta.fallback_reason` in
`GET /api/v1/me/recommendations` (Swagger at http://127.0.0.1:8000/docs); the backend log line
`AI recommendations failed (reason)`; the Admin page line under "Live metrics"; the Activity page on openrouter.ai.

### 2b. Creating the Telegram bot (optional)

Without a bot everything still works: with `DEV_MODE=true` the verify page shows a "Simulate" box,
and monitoring alerts appear in the admin's bell and on the Admin page. Create a bot when you want real
verification and alerts on your phone.

**1. Create the bot.** In Telegram, open [@BotFather](https://t.me/BotFather), send `/newbot`, choose a
name and a username ending in `bot` (e.g. `beav_team14_bot`). BotFather replies with a token like
`123456789:AAE...`. Keep it secret: anyone with the token controls the bot.

**2. Put it in `backend/.env`** (the username without `@`):

```
TELEGRAM_BOT_TOKEN=123456789:AAE...
TELEGRAM_BOT_USERNAME=beav_team14_bot
```

**3. Restart the backend.** The log should say `Telegram bot polling started (@beav_team14_bot)`.
Now "Verify with Telegram" on the website opens your bot, and pressing **Start** verifies the account.

**4. Team alert chat (for monitoring alerts).**
1. Create a Telegram group for your team and add the bot to it.
2. In the group, send `/start@beav_team14_bot` (bots only see commands in groups).
3. Stop the backend for a moment (it reads the bot's messages itself), then open
   `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` in a browser.
4. Find `"chat":{"id":-100...` and copy the number, including the minus sign.
5. Put it in `backend/.env` as `TELEGRAM_ALERT_CHAT_ID=-100...`, then start the backend again.

**5. Test it.** With the backend running, run `python scripts/trigger_alert.py submissions`: the alert
should arrive in the group within a few seconds.

| Problem | Fix |
|---|---|
| Bot doesn't answer `/start` | Check the token in `.env` and restart the backend |
| Log shows `Conflict` / `409` | Two backends are running with the same bot: stop one |
| `getUpdates` shows nothing | Send the `/start@…` command in the group again; stop the backend while checking |
| Verify button opens the wrong bot | `TELEGRAM_BOT_USERNAME` doesn't match the bot's username |

Never commit the token: it is in `backend/.env`, which git ignores.

### 2c. Database migrations (Alembic)

The database tables are created and changed by **migrations** in `backend/migrations/versions/`,
not by deleting the database. The backend runs `alembic upgrade head` by itself on every start, so
normally you don't have to do anything. Run from the `backend` folder:

```bash
alembic upgrade head
```

That brings an existing database up to date and **keeps its data**. A database made before migrations
existed is recognised and adopted automatically.

When you change a model in `backend/app/models/`, create a migration and apply it:

```bash
alembic revision --autogenerate -m "describe the change"
```

```bash
alembic upgrade head
```

Read the generated file in `migrations/versions/` before committing it. `alembic current` shows the
database's version. `python -m app.seed --reset` is only for demo data, not for upgrades.

---

## 3. Run the tests

**Automated API tests (pytest).** They use a temporary database, so they never touch your demo data.

```bash
cd backend && .venv/bin/pytest -q
```

`tests/test_api.py` covers the features end to end, `tests/test_ai.py` the AI checks and backup
(with a fake OpenRouter, so no key or internet is needed), `tests/test_monitoring.py` the metrics,
thresholds and alerts, `tests/test_hardening.py` the code-review fixes (dev mode, AI privacy,
simultaneous applications, transactions, migrations; see [docs/REVIEW_FIXES.md](docs/REVIEW_FIXES.md)).
To run the same tests on PostgreSQL: `TEST_DATABASE_URL=postgresql+psycopg://user@localhost:5432/beavtest .venv/bin/pytest -q`.

**AI evaluation.** Measures the recommendation feature on 18 labelled cases
(`backend/eval/recommendation_test_set.json`). Results are saved in `backend/eval/results/`.

```bash
cd backend && .venv/bin/python scripts/evaluate_ai.py --mode rules
```

```bash
cd backend && .venv/bin/python scripts/evaluate_ai.py --mode ai
```

The second one uses the real model (needs the key, uses 18 of your 50 free daily requests).

**Postman collection.** `docs/postman_collection.json` keeps the prototype's 6 folders (greeting,
CRUD, 401, 404 for other organizations, 400 validation, 404/405/409) and adds 3 folders for the
final project (accounts and Telegram, applications and notifications, groups/analytics/AI/invitations).
The data lives in a database now, so reset it before each run (the prototype reset on restart).
The collection uses the demo tokens, so the backend must run with `DEV_MODE=true` in `backend/.env`.
With the backend running, from the project's main folder:

```bash
cd backend && .venv/bin/python -m app.seed --reset && cd ..
```

```bash
npx newman run docs/postman_collection.json
```

In the Postman desktop app: Import → choose the file → Run collection. Use "No environment":
the collection has its own variables (`baseUrl`, the three tokens).

---

## 4. How the requirements are covered

Use cases with their main and error paths: [docs/USE_CASES.md](docs/USE_CASES.md).

| ID | Requirement | Backend (service) | Website (page) |
|---|---|---|---|
| FR-01 | Register and log in | `services/auth_service.py` | `pages/auth/Login.jsx`, `Register.jsx` |
| FR-02 | Manage profile and account | `services/profile_service.py` | `pages/account/Profile.jsx` |
| FR-03 | Create, edit, publish, close forms | `services/form_service.py` | `pages/org/FormEditor.jsx`, `OrgForms.jsx` |
| FR-04 | Browse forms and apply | `form_service.browse`, `submission_service.apply` | `pages/volunteer/Discover.jsx`, `FormDetail.jsx` |
| FR-05 | Review applications | `submission_service.review` | `pages/org/FormReview.jsx`, `ApplicationCard.jsx` |
| FR-06 | Analytics dashboard | `services/analytics_service.py` | `pages/org/OrgOverview.jsx` |
| FR-07 | Organizations manage groups | `services/group_service.py` | `pages/org/OrgGroups.jsx` |
| FR-08 | Discover, join and chat in groups | `group_service.join`, `post_message` | `pages/groups/Groups.jsx`, `GroupDetail.jsx` |
| FR-09 | Telegram verification, one Telegram account per user | `auth_service.link_telegram`, `integrations/telegram_bot.py` | `pages/auth/Verify.jsx` |
| FR-10 | Submitted forms, groups and history | `submission_service.history` | `pages/volunteer/Activity.jsx` |
| FR-11 | AI recommendations | `services/recommendation_service.py` → `ai_service.recommend` | Discover → "Recommended for you" |
| FR-12 | AI summary + PDF export | `services/summary_service.py` → `ai_service.summarize`, `exports/summary_pdf.py` | `pages/org/AiSummaryPanel.jsx` |
| FR-13 | Notifications | `services/notification_service.py` (bell + Telegram) | `pages/account/Notifications.jsx` |
| FR-14 | Privacy | see below | |
| FR-15 | Invitation links with roles | `services/invitation_service.py` | `pages/org/OrgMembers.jsx`, `pages/Invite.jsx` |

**Privacy (FR-14), in practice:** no email or phone is collected. Passwords are hashed (PBKDF2) and
login tokens are stored only as hashes. Someone outside an organization gets **404** (not 403) for its
private data, so they can't even tell it exists. Applicants' Telegram IDs are never shown. Analytics
are counts only, and interests/skills appear only when 2 or more applicants share them. The AI
receives only allowlisted fields: no names, usernames, bios, Telegram IDs or contact data, and no
free-text answers unless `AI_SEND_FREE_TEXT=true` (details and limits in [docs/AI.md](docs/AI.md)). Users can
delete their account.

**Roles inside an organization:** `owner` (everything), `manager` (forms, groups, reviews,
analytics), `reviewer` (reviews and analytics). Defined in one place: `backend/app/core/permissions.py`.

---

## 5. Monitoring and alerts

Full details: [docs/MONITORING.md](docs/MONITORING.md). Response steps: [docs/RUNBOOK.md](docs/RUNBOOK.md).

| Metric | Type | Alert when | Why this threshold |
|---|---|---|---|
| API response time (p95) | system | ≥ 1000 ms over 5 min (min. 20 requests) | Normal p95 is under 100 ms; a second or more feels broken |
| API server error rate (5xx) | system | ≥ 5% over 5 min (min. 20 requests) | 5xx are our bugs; more than 1 in 20 means a feature is broken |
| Failed applications | business | ≥ 5 in 1 minute | A few typos are normal; 5 a minute means volunteers are blocked |
| AI fallback rate | AI | ≥ 25% over 15 min (min. 4 calls) | 1 in 4 answers from backup rules = AI down or out of quota |
| AI response time (p95) | AI | ≥ 10 s over 15 min (min. 4 calls) | People give up waiting after about 10 seconds |

The alert message names the metric, its value and the threshold, for example:
`[ALERT] Failed applications per minute = 5 failures (threshold >= 5 failures, last 1 min). What to do: docs/RUNBOOK.md#failed-applications`.
It goes to the team's Telegram chat, the admin's bell and the Admin page ("Live metrics").

**Live alert demo** (backend running, demo data loaded):

```bash
cd backend && .venv/bin/python scripts/trigger_alert.py submissions
```

Other scenarios: `errors` (server error rate) and `ai` (AI outage → backup rules → fallback alert).

The security rules from the proposal still run too: duplicate Telegram registration, 5 failed logins
(account locked 15 min), 5 invalid invitation uses, 3 failed Telegram deliveries, and the backend
health check (a separate script, because a crashed API can't report itself):

```bash
cd backend && .venv/bin/python scripts/healthcheck_monitor.py
```

---

## 6. API in short

Full documentation: [docs/API.md](docs/API.md) (also live at http://127.0.0.1:8000/docs).

Base URL `/api/v1`. Send `Authorization: Bearer <token>` (you get the token from login/register).
Every response has the same shape, like in our Assignment 2 prototype:

```json
{ "success": true, "message": "OK", "data": { }, "meta": { } }
{ "success": false, "error": { "code": "VALIDATION_ERROR", "message": "…", "details": [ ] } }
```

Error codes: `VALIDATION_ERROR` (400), `UNAUTHORIZED` (401), `FORBIDDEN` / `NOT_VERIFIED` (403),
`NOT_FOUND` (404), `METHOD_NOT_ALLOWED` (405), `CONFLICT` / `ALREADY_APPLIED` / `FORM_CLOSED` /
`DUPLICATE_TELEGRAM` (409), `TOO_MANY_ATTEMPTS` (429), `INTERNAL_ERROR` (500).

**What came from the prototype:**

| Prototype file | In beav | What it does |
|---|---|---|
| `app/errors.py` | `backend/app/core/errors.py` | Response envelope, readable validation messages, 404/405/500 handlers |
| `app/auth.py` | `backend/app/api/deps.py` + `services/auth_service.py` | Bearer token checks with the same 401 messages; the 3 demo tokens |
| `app/schemas.py` | `backend/app/schemas/form.py` | Strict form rules (types, lengths, capacity 1-10000, at least one question, no unknown fields) |
| `app/services/forms_service.py` | `backend/app/services/form_service.py` | Ownership with 404 not 403, admin manages all forms, duplicate title → 409, pagination + status filter |
| `app/data.py` | `backend/app/seed/prototype_forms.py` | Mock forms 101-105 (and 999 still doesn't exist) |
| `app/routers/greeting.py` | `backend/app/api/routers/greeting.py` | HTML greeting page at `/api/v1/greeting` |
| `postman_collection.json` | `docs/postman_collection.json` | Same 6 folders + 3 new ones |
| `docs/API.md` | `docs/API.md` | Rewritten for the full API, with a "what changed" table |

---

## 7. Project structure

Why it is built this way (layers, cohesion, coupling, alternatives): [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```
backend/app/
  main.py          wires everything together (no logic)
  api/             HTTP only
    routers/         one file per area: auth, organizations, forms, submissions, groups,
                     insights (analytics + AI), notifications, admin, health, greeting, dev (demo only)
    deps.py          who is calling (token, verified, volunteer, admin)
    serializers.py   which fields each response contains (privacy lives here)
  services/        business rules, one file per area (auth, profile, organization, invitation, form,
                   submission, group, notification, analytics, recommendation, summary, ai, admin)
  repositories/    database queries only (user, organization, form, group, activity)
  models/          tables (user, organization, form, group, activity)
  schemas/         request validation (Pydantic), one file per area
  ai/              client (OpenRouter), prompts, privacy, validation, fallback
  monitoring/      rules (thresholds), metrics, alerts, events, security rules, middleware
  integrations/    Telegram client + bot worker
  exports/         PDF of the AI summary
  core/            settings, database, error format, password hashing, role permissions
  seed/            demo data (prototype forms 101-105 + extra data)
backend/migrations/  Alembic database migrations (versions/0001_initial_schema.py, ...)
backend/scripts/   healthcheck_monitor.py, trigger_alert.py, evaluate_ai.py
backend/eval/      AI test set + results
backend/tests/     test_api.py, test_ai.py, test_monitoring.py

frontend/src/
  main.jsx         providers;  App.jsx  all routes and who may open them
  api/             the ONLY place with URLs: client.js + one file per area (forms.js, groups.js, ...)
  auth/            login state (AuthContext)
  components/      layout, UI pieces, cards, charts, question inputs
  pages/           auth/ volunteer/ groups/ account/ org/ admin/ (one file per screen)
```

---

## 8. Team and contributions

| Member | Student ID | Areas in this repository |
|---|---|---|
| **Nuray Aghayeva** | `23796` | Backend setup, database tables, error handling, serializers, forms and applications, analytics, AI and PDF export, app entry point, automated tests; website base (routes, API client, login state, styles, layout); organization pages and form builder; `docs/API.md` |
| **Leyla Aghayeva** | `17752` | Git setup, token checks and password security, validation rules, monitoring and Telegram bot, roles and permissions, accounts, organizations and invitations, groups, notifications and admin endpoints, greeting page, demo data, health check script; account, volunteer and admin pages; Postman collection |
| **Both** | | Requirements and design, the API contract from Assignment 2, the restructuring after the instructor's feedback (layers, OpenRouter AI, monitoring metrics, extra data), testing, documentation, presentation |

More detail, including what came from Assignment 2, is in [CONTRIBUTORS.md](CONTRIBUTORS.md).

### Commit summary

Run this to see the current numbers of commits per member:

```bash
git shortlog -sn --all
```

`.mailmap` joins each member's Git names (for example commits made on the GitHub website), so each person is counted once.
