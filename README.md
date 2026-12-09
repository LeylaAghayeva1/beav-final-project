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
| Backend | Python, FastAPI |
| Database | SQLAlchemy, SQLite by default, PostgreSQL with one setting |
| AI | Claude API (optional), with a free offline fallback |
| Monitoring | Python logging + alerts to a Telegram channel |
| Testing | pytest (16 end-to-end API tests), Postman / Newman (71 requests, 193 tests) |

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
| `admin` | Platform administrator (Admin page) |

`python -m app.seed --reset` deletes everything and recreates this demo data.

For API testing, the prototype's tokens still work while `DEV_MODE=true`:
`Bearer user-a-token` (greenbaku), `Bearer user-b-token` (helpganja), `Bearer admin-token` (admin).
The greeting page is at http://127.0.0.1:8000/api/v1/greeting.

---

## 2. Optional settings (`backend/.env`)

Copy `backend/.env.example` to `backend/.env`. Everything works without it.

**Telegram bot (real verification).** Without a bot, `DEV_MODE=true` shows a "Simulate" box on the
verify page. To use a real bot: create one with [@BotFather](https://t.me/BotFather), then set
`TELEGRAM_BOT_TOKEN` and `TELEGRAM_BOT_USERNAME`. The backend starts the bot by itself. To get
monitoring alerts in your team's channel, add the bot to the channel and set `TELEGRAM_ALERT_CHAT_ID`.

**Claude AI.** The default `AI_PROVIDER=local` uses simple built-in rules (free, offline). Set
`AI_PROVIDER=claude` and `ANTHROPIC_API_KEY=...` to use Claude (`claude-opus-5-5`). If Claude fails,
beav falls back to the built-in rules so the page still works. Calls to Claude cost money per request.

**PostgreSQL.** Set `DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/beav`.
Tables are created automatically on start.

---

## 3. Run the tests

**Automated API tests (pytest).** They use a temporary database, so they never touch your demo data.

```bash
cd backend && .venv/bin/pytest -q
```

**Postman collection.** `docs/postman_collection.json` keeps the prototype's 6 folders (greeting,
CRUD, 401, 404 for other organizations, 400 validation, 404/405/409) and adds 3 folders for the
final project (accounts and Telegram, applications and notifications, groups/analytics/AI/invitations).
The data lives in a database now, so reset it before each run (the prototype reset on restart).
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

| ID | Requirement | Where |
|---|---|---|
| FR-01 | Register and log in as volunteer or organization | `routers/auth.py`, `pages/Auth.jsx` |
| FR-02 | Manage profile and account | `PATCH /me`, `/me/password`, `DELETE /me`, `pages/Profile.jsx` |
| FR-03 | Create, edit, publish, close forms | `routers/forms.py`, `pages/OrgForm.jsx` (form builder) |
| FR-04 | Browse forms and apply | `GET /forms`, `POST /forms/{id}/submissions`, `pages/Discover.jsx`, `FormDetail.jsx` |
| FR-05 | Review applications | `GET /forms/{id}/submissions`, `PATCH /submissions/{id}`, review screen |
| FR-06 | Analytics dashboard | `routers/analytics.py`, Organization → Overview |
| FR-07 | Organizations manage groups | `routers/groups.py`, Organization → Groups |
| FR-08 | Volunteers discover, join and chat in groups | `pages/Groups.jsx` (chat refreshes every 5 s) |
| FR-09 | Telegram verification, one Telegram account per user | `services.link_telegram`, `telegram.py`, `pages/Auth.jsx → Verify` |
| FR-10 | Submitted forms, groups and history | `GET /me/history`, `pages/Activity.jsx` |
| FR-11 | AI recommendations | `ai.recommend`, "Recommended for you" on Discover |
| FR-12 | AI summary of responses + PDF export | `ai.summarize`, `pdf_report.py`, form → AI summary |
| FR-13 | Notifications (form updates, status changes, group activity) | `services.notify`, bell icon, also sent by Telegram |
| FR-14 | Privacy | see below |
| FR-15 | Invitation links with roles, accept/decline on web or in Telegram | `routers/organizations.py`, `pages/Invite.jsx`, Members tab |

**Privacy (FR-14), in practice:** no email or phone is collected. Passwords are hashed (PBKDF2) and
login tokens are stored only as hashes. Someone outside an organization gets **404** (not 403) for its
private data, so they can't even tell it exists. Applicants' Telegram IDs are never shown. Analytics
are counts only, and interests/skills appear only when 2 or more applicants share them. The AI
receives answers without names. Users can delete their account.

**Roles inside an organization:** `owner` (everything), `manager` (forms, groups, reviews,
analytics), `reviewer` (reviews and analytics).

---

## 5. Monitoring and alerts

All rules from the proposal are implemented in `backend/app/monitoring.py`. Alerts are logged,
saved (visible on the **Admin** page) and sent to the team's Telegram channel if configured.

| What | Trigger | Message |
|---|---|---|
| Duplicate registration | Telegram ID already linked | `[WARNING] Duplicate registration attempt detected…` |
| Failed logins | 5 failures for one account in 15 min (account is locked 15 min, user is notified) | `[ALERT] Multiple failed login attempts…` |
| Invalid invitations | 5 expired/revoked/invalid uses in 10 min | `[WARNING] Multiple invalid organization invitation attempts…` |
| Backend health | 3 failed checks in a row | `[ALERT] Backend service may be down…` |
| Form submission errors | 5 failures within 1 minute | `[WARNING] Form submission errors detected…` |
| AI failures | over 10% failed in 5 min (at least 20 requests) | `[WARNING] AI service failure rate exceeded 10%…` |
| Telegram failures | 3 failed deliveries in a row | `[ALERT] Telegram bot service failure…` |

The health check runs as a separate script, because a crashed API can't report itself:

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
| `app/errors.py` | `backend/app/errors.py` | Response envelope, readable validation messages, 404/405/500 handlers |
| `app/auth.py` | `backend/app/auth.py` + `deps.py` | Bearer token checks with the same 401 messages; the 3 demo tokens |
| `app/schemas.py` | `backend/app/schemas.py` | Strict form rules (types, lengths, capacity 1-10000, at least one question, no unknown fields) |
| `app/services/forms_service.py` | `backend/app/routers/forms.py` | Ownership with 404 not 403, admin manages all forms, duplicate title → 409, pagination + status filter |
| `app/data.py` | `backend/app/data.py` → seed | Mock forms 101-105 (and 999 still doesn't exist) |
| `app/routers/greeting.py` | `backend/app/routers/greeting.py` | HTML greeting page at `/api/v1/greeting` |
| `postman_collection.json` | `docs/postman_collection.json` | Same 6 folders + 3 new ones |
| `docs/API.md` | `docs/API.md` | Rewritten for the full API, with a "what changed" table |

---

## 7. Project structure

```
backend/
  app/
    main.py            app setup, routers, error handlers
    config.py          settings from environment / .env
    database.py        SQLAlchemy engine and session
    models.py          tables
    schemas.py         request validation (Pydantic)
    serializers.py     what each response contains (privacy lives here)
    services.py        shared logic: roles, Telegram linking, invitations, notifications
    auth.py            bearer token reading + prototype demo tokens
    data.py            the prototype's mock forms (seeded as 101-105)
    deps.py            "who is calling and what may they do" checks
    monitoring.py      alert rules
    telegram.py        bot: verification, invitations, notifications, alerts
    ai.py              recommendations + summaries (Claude or built-in)
    pdf_report.py      PDF export of AI summaries
    seed.py            demo data
    routers/           auth, organizations, forms, groups, analytics, ai, greeting, misc (notifications, admin, health)
  scripts/healthcheck_monitor.py
  tests/test_api.py
docs/
  API.md               full API documentation
  postman_collection.json
frontend/
  src/
    main.jsx           routes
    api.js             fetch wrapper
    auth.jsx           login state
    styles.css         design tokens (nude + baby blue)
    components/        layout, UI pieces, charts, question inputs
    pages/             one file per screen
  public/beav.png      our mascot
```

---

## 8. Team and contributions

| Member | Student ID | Areas in this repository |
|---|---|---|
| **Nuray Aghayeva** | `23796` | Backend setup, database tables, error handling, serializers, forms and applications, analytics, AI and PDF export, app entry point, automated tests; website base (routes, API client, login state, styles, layout); organization pages and form builder; `docs/API.md` |
| **Leyla Aghayeva** | `17752` | Git setup, token checks and password security, validation rules, monitoring and Telegram bot, roles and permissions, accounts, organizations and invitations, groups, notifications and admin endpoints, greeting page, demo data, health check script; account, volunteer and admin pages; Postman collection |
| **Both** | | Requirements and design, the API contract from Assignment 2, testing, documentation, presentation |

More detail, including what came from Assignment 2, is in [CONTRIBUTORS.md](CONTRIBUTORS.md).

### Commit summary

Output of `git shortlog -sn --all`:

```
    35	NurayAghayeva
    28	LeylaAghayeva1
```

`.mailmap` joins each member's Git names (for example commits made on the GitHub website), so each person is counted once.
