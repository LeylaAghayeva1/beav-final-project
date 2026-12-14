# beav: AI feature

## 1. What the AI does (a defined task inside a use case)

| Feature | Use case | Input | Output |
|---|---|---|---|
| **Recommendations** (FR-11) | UC-5, Discover page | Volunteer's interests, skills, city + list of open forms and groups | Up to 6 picks, each `{type, id, reason}` |
| **Form summary** (FR-12) | Organization → form → AI summary | Answer statistics + anonymous long free-text answers | `{overview, preferences, highlights, suggestions}`, exported as PDF |

Model: **NVIDIA Nemotron 3.5 Super VL (free)**, model id `nvidia/nemotron-3.5-super-vl:free`, called through
OpenRouter's OpenAI-compatible API (`POST https://openrouter.ai/api/v1/chat/completions`).

## 2. Why this approach

- **Why AI at all:** volunteers describe themselves in their own words ("pets", "jogging", "kids and books").
  Keyword rules only match exact tags; a language model understands that "pets" fits a cat shelter.
  Our evaluation shows exactly this gap (section 5).
- **Why Nemotron through OpenRouter:** free, large context, follows "answer in this JSON shape" instructions,
  and OpenRouter is one plain HTTP endpoint: changing the model later is one line in `.env`.
- **Why keep the rule-based backup:** the free tier allows 20 requests/minute and 50/day and can be slow
  or unavailable. The page must always work, so the backup rules answer whenever the AI can't.

## 3. How a request flows (code)

```
recommendation_service.recommend()        collects candidates from the database
  └─ ai_service.recommend()               try AI → check → else backup, and record metrics
       ├─ ai/prompts.py                   builds the instructions
       ├─ ai/privacy.py                   removes names, phones, emails, @handles, links
       ├─ ai/client.py                    calls OpenRouter (timeout 25 s), extracts the JSON
       ├─ ai/validation.py                checks the answer against our rules
       └─ ai/fallback.py                  backup rules if anything goes wrong
```

The numbers in a summary (applications, statuses, answer counts) are always computed by our code,
never by the AI; the AI only writes the sentences.

## 4. Output checks (rules) and safe fallback

| Rule | Recommendations | Summary |
|---|---|---|
| Shape | `{"items": [...]}` | `overview` text 20-800 chars; lists of ≤ 5 texts ≤ 300 chars |
| No invented data | every `(type, id)` must be in the candidate list we sent | numbers come from us, not the AI |
| No duplicates | yes | |
| Reason length | 5-200 characters | |
| No personal data | no phone number or email in the text | same |
| If nothing valid | whole answer rejected → backup rules | → backup rules |

Fallback triggers: no API key, timeout, network error, HTTP 429 (rate limit), 401/403 (bad key), other
HTTP errors, provider error inside the response, broken JSON, an answer that breaks a rule above.
Every API response says who answered: `meta.provider` = `ai` or `rules`, plus `fallback_reason`.

**Security:** the API key is read only from `backend/.env` (never committed, never sent to the browser).
The browser calls our backend; our backend calls OpenRouter.

**Privacy (data minimization):** the free OpenRouter endpoint may log prompts, so the payload is built
from explicit allowlists in `ai/privacy.py`, not by sending data and hoping to clean it:

| Sent to the AI | Never sent |
|---|---|
| Recommendations: the volunteer's interests, skills, city; each candidate's type, id, title, tags, location, spots left and description (all written by organizations; emails, links, phone and long numbers removed) | User ids, usernames, display names, bios, Telegram IDs, contact data |
| Summaries: counts and percentages we computed, interests/skills shared by 2+ applicants, the form's title and description | Volunteers' free-text answers (by default) |

Free-text answers can be switched on with `AI_SEND_FREE_TEXT=true`. Then each answer is checked and
**dropped entirely** if it contains an email, link, phone or long number, @handle, a self-introduction
("my name is", "mənim adım", "меня зовут") or a capitalised word inside a sentence (how names usually
appear). **Honest limitation:** this is a cautious filter, not guaranteed anonymization. A name written in
lower case or a very personal story can still pass, which is why the option is off by default.
Logs record only the short failure reason, never prompts or provider messages.

Tests: `backend/tests/test_hardening.py` records the exact request sent to the (fake) provider and checks
that names, usernames, Telegram IDs, phones, emails, handles, links and Azerbaijani/Russian
self-introductions are not in it, including a real end-to-end summary of form 106.
Tests: `backend/tests/test_ai.py` (good answer used; invented items removed; bad JSON, timeout and rate
limit fall back; phone number in output rejected; personal data scrubbed before sending).

## 5. Measured result

Test set: `backend/eval/recommendation_test_set.json`: 18 volunteer profiles, each with the items our team
agreed are good matches. 12 "exact" cases use the same words as the tags; 6 "synonyms" cases describe the
same interests in other words.

Run: `python scripts/evaluate_ai.py --mode rules` (offline) and `--mode ai` (real model, 18 requests).

**Backup rules** (measured, `eval/results/rules.md`):

| Metric | Result |
|---|---|
| Top-3 hit rate | 94.4% |
| Top-3 precision, all cases | 89.8% |
| Top-3 precision, "exact" cases | 100.0% |
| Top-3 precision, "synonyms" cases | 69.4% |
| Response time | under 1 ms |

**AI (Nemotron):** run `python scripts/evaluate_ai.py --mode ai` with your key; it writes
`eval/results/ai.md` with the same metrics plus *valid output rate* (share of answers that passed our
checks), *fallback rate* and *average / p95 response time*. Put that table here before the presentation.

How to read it: the rules are perfect when people use our exact tag words but miss about a third of good
matches when they use their own words. The AI run shows how much of that gap the model closes and what
it costs in response time; the fallback rate shows how often the free tier let us down.
