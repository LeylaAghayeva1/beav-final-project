"""Remove personal data before anything is sent to the AI (FR-14).

The free OpenRouter endpoint for Nemotron may log prompts, so we send the
minimum: interests, skills and city for recommendations, and anonymous,
cleaned free-text answers for summaries. Never names, usernames, phone
numbers, emails or Telegram IDs.
"""
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
_URL = re.compile(r"https?://\S+|www\.\S+")
_PHONE = re.compile(r"\+?\d[\d\s().-]{6,}\d")
_HANDLE = re.compile(r"(?<!\w)@\w{3,}")


def scrub(text: str, max_chars: int = 400) -> str:
    """Replace emails, links, phone numbers and @handles with placeholders, and shorten the text."""
    text = _EMAIL.sub("[email]", str(text or ""))
    text = _URL.sub("[link]", text)
    text = _PHONE.sub("[phone]", text)
    text = _HANDLE.sub("[handle]", text)
    return " ".join(text.split())[:max_chars]


def contains_personal_data(text: str) -> bool:
    """Used to check the AI's OUTPUT too: an answer with a phone or email is rejected."""
    text = str(text or "")
    return bool(_EMAIL.search(text) or _PHONE.search(text))


def safe_profile(profile: dict) -> dict:
    """Only the parts of a volunteer profile that the recommender needs."""
    return {
        "interests": list(profile.get("interests") or [])[:12],
        "skills": list(profile.get("skills") or [])[:12],
        "city": scrub(profile.get("city") or "", 60),
    }
