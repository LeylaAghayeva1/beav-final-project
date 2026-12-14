"""What personal data may leave our server for the AI provider (FR-14).

The free OpenRouter endpoint for Nemotron may log prompts, so the rule is DATA MINIMIZATION:
we decide field by field what is sent (an allowlist) instead of trying to clean everything.

What is sent (see prompts.py, which builds the payload only from these allowlists):
  - Recommendations: the volunteer's interests, skills and city (PROFILE_FIELDS) and, for each
    candidate, organization-written text only (CANDIDATE_FIELDS). Never ids of people, usernames,
    names, bios, Telegram IDs or contact details.
  - Summaries: counts and percentages computed by us, labels shared by 2+ applicants, and the
    organization's own form title/description.
  - Volunteers' free-text answers: NOT sent by default (AI_SEND_FREE_TEXT=false).

If an organization turns AI_SEND_FREE_TEXT on, each answer is checked conservatively by
`safe_free_text_answers`: an answer is DROPPED (not sent at all) when it contains anything that
looks like an identifier: email, link, phone or long number, @handle, a self-introduction
("my name is", "mənim adım", "меня зовут"...) or a capitalised word in the middle of a sentence
(which is how names usually appear). This is a heuristic, NOT guaranteed anonymization: a name
written in lower case, or a very specific personal story, can still get through. That residual
risk is why the option is off by default.
"""
import re

# ---------------------------------------------------------------- allowlists

PROFILE_FIELDS = ("interests", "skills", "city")
CANDIDATE_FIELDS = ("type", "id", "title", "tags", "location", "spots_left", "description")

# ---------------------------------------------------------------- patterns

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_URL = re.compile(r"https?://\S+|www\.\S+")
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_LONG_NUMBER = re.compile(r"\b\d{5,}\b")               # Telegram IDs, ID card numbers, ...
_HANDLE = re.compile(r"(?<!\w)@\w{3,}")
_SELF_INTRO = re.compile(
    r"\b(my name is|i am called|call me|i'm [A-ZÇƏĞIİÖŞÜ]|i am [A-ZÇƏĞIİÖŞÜ]|"
    r"mənim adım|adım|məni .* çağırırlar|меня зовут|я\s+[А-Я])", re.IGNORECASE)
_SENTENCE_END = re.compile(r"[.!?\n]+")
_WORD = re.compile(r"[^\W\d_]+")


def _capitalised_word_inside_sentence(text: str) -> bool:
    """True for "...and Aylin will come": a capitalised word that is not the first word of a sentence."""
    for sentence in _SENTENCE_END.split(text):
        words = _WORD.findall(sentence)
        if any(w[0].isupper() and len(w) >= 3 for w in words[1:]):
            return True
    return False


def scrub(text: str, max_chars: int = 400) -> str:
    """Replace emails, links, phone/long numbers and @handles with placeholders, and shorten the text.

    Used for text written by ORGANIZATIONS (form descriptions) and short tags. It does not remove
    names; volunteers' own free text goes through `safe_free_text_answers` instead.
    """
    text = _EMAIL.sub("[email]", str(text or ""))
    text = _URL.sub("[link]", text)
    text = _PHONE.sub("[phone]", text)
    text = _LONG_NUMBER.sub("[number]", text)
    text = _HANDLE.sub("[handle]", text)
    return " ".join(text.split())[:max_chars]


def contains_personal_data(text: str) -> bool:
    """Used to check the AI's OUTPUT too: an answer with a phone, email or long number is rejected."""
    text = str(text or "")
    return bool(_EMAIL.search(text) or _PHONE.search(text) or _LONG_NUMBER.search(text))


def looks_identifying(text: str) -> bool:
    """Conservative check for volunteers' free text. True = do not send this answer to the AI."""
    text = str(text or "").strip()
    if contains_personal_data(text) or _URL.search(text) or _HANDLE.search(text):
        return True
    if _SELF_INTRO.search(text):
        return True
    return _capitalised_word_inside_sentence(text)  # (words of 1-2 letters such as "I" are ignored)


def safe_free_text_answers(text_answers: dict[str, list[str]], max_chars: int = 300) -> tuple[dict[str, list[str]], int]:
    """Keep only answers that pass `looks_identifying`. Returns (kept answers, number dropped)."""
    kept: dict[str, list[str]] = {}
    dropped = 0
    for label, answers in text_answers.items():
        ok = [" ".join(str(a).split())[:max_chars] for a in answers if not looks_identifying(a)]
        dropped += len(answers) - len(ok)
        if ok:
            kept[label] = ok
    return kept, dropped


def safe_profile(profile: dict) -> dict:
    """Only the allowlisted parts of a volunteer profile, each cleaned."""
    return {
        "interests": [scrub(t, 30) for t in (profile.get("interests") or [])[:12]],
        "skills": [scrub(t, 30) for t in (profile.get("skills") or [])[:12]],
        "city": scrub(profile.get("city") or "", 60),
    }


def safe_candidate(candidate: dict) -> dict:
    """Only the allowlisted fields of a form/group, with organization-written text cleaned."""
    out = {k: candidate.get(k) for k in CANDIDATE_FIELDS}
    out["title"] = scrub(candidate.get("title") or candidate.get("name") or "", 120)
    out["tags"] = [scrub(t, 30) for t in candidate.get("tags") or []]
    out["location"] = scrub(candidate.get("location") or "", 120)
    out["description"] = scrub(candidate.get("description") or "", 240)
    return out
