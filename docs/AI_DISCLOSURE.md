# AI-use disclosure

**Project:** beav · CSCI 3509 · Team 14 (Nuray Aghayeva, Leyla Aghayeva)

## AI inside the product

| Tool | Where | How its output is checked |
|---|---|---|
| NVIDIA Nemotron 3.5 Super VL (free), through OpenRouter | Recommendations (FR-11) and form summaries (FR-12) | Every answer is checked by `backend/app/ai/validation.py` (only real items, length limits, no phone/email, correct JSON shape). If it fails, the rule-based backup answers. Measured on an 18-case test set (`docs/AI.md`). |

## AI tools we used to build the project

| Tool | Where we used it | How we checked the output |
|---|---|---|
| Claude (Anthropic) | Restructuring the code into layers after our instructor's feedback (backend services/repositories, frontend `api/` modules, splitting pages); OpenRouter client, output checks and fallback; monitoring metrics and alerts; extra demo data; tests; drafting documentation (README, use cases, architecture, runbook) | We ran the automated tests (30 pytest tests), the Postman collection (72 requests, 193 assertions) and the frontend build after every change; clicked through every page as volunteer, organization and admin; ran the live alert demo; read the code and asked for explanations of every part we present. |
| *(add any other tool you used, e.g. ChatGPT or GitHub Copilot, and where)* | | |

## What stayed ours

The project idea, requirements (FR-01 to FR-15), failure scenarios and monitoring rules from the proposal,
the Assignment 2 prototype design, the choice of model, the labelled test set and the final review of every
change. We can explain every file we present.
