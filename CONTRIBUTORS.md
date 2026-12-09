# Contributors

**Project:** beav, volunteer registration platform
**Course:** CSCI 3509 Intro to Software Engineering, Fall 2026, ADA University
**Team:** Team 14 · Instructor: Kamila Ismayilova

| Name | Student ID | GitHub account |
|---|---|---|
| Nuray Aghayeva | `23796` | [@NurayAghayeva](https://github.com/NurayAghayeva) |
| Leyla Aghayeva | `17752` | [@LeylaAghayeva1](https://github.com/LeylaAghayeva1) |

## Project proposal

Both members discussed the project idea and chose the technologies, defined and refined the
functional requirements (FR-01 to FR-15), and identified possible system failures and how to handle
them (the monitoring and alerting rules).

## Assignment 2: API prototype (ported into this project)

The prototype lives at [LeylaAghayeva1/api-prototype](https://github.com/LeylaAghayeva1/api-prototype).
Its code is now part of beav; each ported file says where it came from.

| Name | Prototype work | Where it is in beav now |
|---|---|---|
| Nuray Aghayeva | Response envelope and centralized error handling; application setup; forms service with ownership rules; CRUD routes for forms with pagination and status filter | `backend/app/errors.py`; ownership (404 not 403), pagination and status filter in `backend/app/routers/forms.py` |
| Leyla Aghayeva | Mock data; bearer token authentication; request validation schemas; 409 duplicate-title check; HTML greeting page; Postman collection | `backend/app/data.py`, `backend/app/auth.py`, form rules in `backend/app/schemas.py`, `_check_title_is_unique` in `routers/forms.py`, `backend/app/routers/greeting.py`, `docs/postman_collection.json` |

Shared: the API contract (forms as the main resource, error codes, the 404-instead-of-403 decision),
`API.md` (now `docs/API.md`), Postman testing and the demo video.

## Final project

| Name | Backend | Website | Docs |
|---|---|---|---|
| Nuray Aghayeva | Requirements and settings, database connection and tables (`config.py`, `database.py`, `models.py`), error handling (`errors.py`), serializers, forms and applications (`routers/forms.py`), analytics, AI recommendations and summaries with PDF export (`ai.py`, `pdf_report.py`, `routers/ai.py`), app entry point (`main.py`), automated tests | Project setup, routes, API client, login state, styles, layout and UI components, charts and question inputs, organization pages (`Org.jsx`) and form builder (`OrgForm.jsx`) | `docs/API.md` |
| Leyla Aghayeva | `.gitignore` and `.mailmap`, token checks (`auth.py`), password hashing and login tokens (`security.py`), validation (`schemas.py`), monitoring and Telegram bot, roles, notifications and invitations (`services.py`), permission checks (`deps.py`), accounts, organizations, groups, notifications and admin endpoints, greeting page, demo data (`data.py`, `seed.py`), health check script | Landing, login, register and verify pages, profile, notifications, invitations, discover, form, activity, groups and admin pages | `docs/postman_collection.json`, `README.md` |
