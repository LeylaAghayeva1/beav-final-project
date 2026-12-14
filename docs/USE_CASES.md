# beav: use cases

Five use cases, each shown in the live demo. Demo password for every account: `beav1234`.

---

## UC-1: A volunteer finds an opportunity and applies

| | |
|---|---|
| **Actor** | Volunteer (`vol_aylin`) |
| **Goal** | Find a suitable opportunity and send an application |
| **Requirements** | FR-04, FR-11, FR-13 |

**Main steps**
1. The volunteer logs in and opens **Discover**.
2. beav shows "Recommended for you" (UC-5) and all open forms, with search and tags.
3. The volunteer opens a form, answers the questions and presses **Send application**.
4. The backend checks every answer against the form's questions and saves the application as *pending*.
5. The volunteer sees "Application sent!" and the form appears in **My activity**.

**Error / alternative paths**
- **Missing or invalid answer** → 400 `VALIDATION_ERROR` with the exact question; nothing is saved; the failure is counted by the "Failed applications" metric.
- **Form is full** → the application is saved as *waitlisted* and the volunteer is told so.
- **Already applied** → 409 `ALREADY_APPLIED`.
- **Form closed** → 409 `FORM_CLOSED`.

**Result** An application exists in the `submissions` table (one per volunteer per form, enforced by a unique constraint).

---

## UC-2: An organization creates and publishes a registration form

| | |
|---|---|
| **Actor** | Organization owner or manager (`greenbaku`) |
| **Goal** | Collect volunteers for an event |
| **Requirements** | FR-03, FR-13, FR-15 |

**Main steps**
1. The owner opens **Organizations → Green Baku → Forms → New form**.
2. They enter title, date, place, number of spots, tags and questions (short answer, paragraph, choices, yes/no, number).
3. They save; the form is a *draft* (only the organization can see it).
4. They press **Publish**; volunteers can now find it on Discover.

**Error / alternative paths**
- **Same title already used in this organization** → 409 `CONFLICT`.
- **Invalid form** (title under 3 characters, capacity outside 1-10000, choice question with fewer than 2 options, no questions) → 400 with the field.
- **A reviewer tries to edit** → 403 (their role can only review); **another organization** → 404.
- **Editing a published form** → every applicant gets a notification (bell + Telegram).

**Result** A published form with status `published` (a database check constraint allows only draft/published/closed).

---

## UC-3: An organization reviews applications and the volunteer is notified

| | |
|---|---|
| **Actor** | Organization reviewer / owner (`pawshelter`), Volunteer |
| **Goal** | Decide who takes part |
| **Requirements** | FR-05, FR-13, FR-14 |

**Main steps**
1. The owner opens a form → **Applications**, filters by status if needed.
2. They open an application, read the answers and the applicant's interests/skills (no Telegram ID or contact data is shown).
3. They choose **Accept / Waitlist / Decline**, add an optional note and press **Save & notify**.
4. The volunteer gets a notification in the bell and in Telegram.

**Error / alternative paths**
- **Accepting when the form is full** → 409 `FORM_FULL` ("Free a spot first").
- **The volunteer already withdrew** → 409.
- **Someone from another organization** opens the applications → 404.

**Result** The application status changes and the volunteer is informed.

---

## UC-4: A new user registers and verifies with Telegram

| | |
|---|---|
| **Actor** | New user, Telegram bot |
| **Goal** | Get a verified account (one real person = one account) |
| **Requirements** | FR-01, FR-09, FR-14 |

**Main steps**
1. The person registers with username, display name and password (no email, no phone).
2. beav shows an 8-character code and a button that opens the beav Telegram bot.
3. They press **Start** in the bot; the bot links their Telegram account to the beav account.
4. The verify page notices it by itself and opens the app.

**Error / alternative paths**
- **This Telegram account is already linked to another beav account** → 409 `DUPLICATE_TELEGRAM` + a monitoring warning.
- **Expired or wrong code** → the bot answers "invalid or expired code".
- **Not verified yet** → every feature answers 403 `NOT_VERIFIED`.
- **No bot configured (demo)** → in DEV_MODE a "Simulate" box does the same step.

**Result** `users.verified_at` is set; `users.telegram_id` is unique in the database.

---

## UC-5: The AI recommends opportunities to a volunteer (AI feature)

| | |
|---|---|
| **Actor** | Volunteer; NVIDIA Nemotron (through OpenRouter) |
| **Goal** | See the 3 best matches with a one-sentence reason each |
| **Requirements** | FR-11, FR-14 |

**Main steps**
1. The volunteer opens **Discover**.
2. The backend collects open forms they haven't applied to and groups they haven't joined.
3. It sends only the allowlisted fields: interests, skills, city and the organizations' candidate list (no names, usernames, bios or contact data) to Nemotron.
4. Nemotron answers in JSON; the backend checks it (every item must exist, reasons 5-200 characters, no phone/email).
5. The page shows the picks with "✨ AI picks (NVIDIA Nemotron)".

**Error / alternative paths**
- **AI slow (over 25 s), rate-limited (429), down, or no API key** → the backup rules choose instead; the page shows "Picked from your interests".
- **AI invents an item or returns broken JSON** → that answer is rejected and the backup rules are used.
- **Too many fallbacks** → the "AI fallback rate" alert fires (≥ 25% over 15 minutes).

**Result** The volunteer always gets recommendations; the response says who made them (`meta.provider` = `ai` or `rules`).

The same pattern runs the **AI summary** of a form's answers (FR-12): Organization → form → AI summary → Generate → Export PDF.
