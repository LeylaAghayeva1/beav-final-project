"""Check the AI's answer against our rules BEFORE showing it to anyone.

The model can make mistakes: invent an item that doesn't exist, return the wrong
shape, write an empty or very long reason, or leak personal data. If an answer
breaks the rules we raise AiValidationError and the service uses the backup
rules instead (see services/ai_service.py).

Recommendation rules
  R1  the answer is {"items": [...]}
  R2  every item's (type, id) exists in the candidate list we sent (no invented items)
  R3  no duplicates
  R4  reason is text, 5-200 characters, with no phone number or email
  R5  at least one item survives R2-R4, otherwise the whole answer is rejected

Summary rules
  S1  "overview" is text, 20-800 characters
  S2  preferences/highlights/suggestions are lists of short texts (max 5 x 300 characters)
  S3  no phone numbers or emails anywhere
"""
from .client import AiError
from .privacy import contains_personal_data


class AiValidationError(AiError):
    def __init__(self, message: str):
        super().__init__("invalid_output", message)


def validate_recommendations(data: dict, candidates: list[dict], limit: int) -> list[dict]:
    """Return the cleaned, rule-checked items (each a full candidate dict + "reason")."""
    items = data.get("items")
    if not isinstance(items, list):                                           # R1
        raise AiValidationError('Expected {"items": [...]}.')
    index = {(c["type"], c["id"]): c for c in candidates}
    seen, out = set(), []
    for item in items:
        if not isinstance(item, dict):
            continue
        key = (item.get("type"), item.get("id"))
        if key not in index or key in seen:                                   # R2, R3
            continue
        reason = item.get("reason")
        if not isinstance(reason, str) or not 5 <= len(reason.strip()) <= 200:  # R4
            continue
        if contains_personal_data(reason):
            continue
        seen.add(key)
        out.append({**index[key], "reason": reason.strip()})
        if len(out) == limit:
            break
    if not out:                                                               # R5
        raise AiValidationError("No valid recommendation in the answer.")
    return out


def _short_texts(value, field: str) -> list[str]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise AiValidationError(f'"{field}" must be a list of texts.')
    return [v.strip()[:300] for v in value if v.strip()][:5]


def validate_summary(data: dict) -> dict:
    overview = data.get("overview")
    if not isinstance(overview, str) or not 20 <= len(overview.strip()) <= 800:  # S1
        raise AiValidationError('"overview" must be 20-800 characters of text.')
    result = {"overview": overview.strip()}
    for field in ("preferences", "highlights", "suggestions"):                   # S2
        result[field] = _short_texts(data.get(field), field)
    all_text = " ".join([result["overview"], *result["preferences"], *result["highlights"], *result["suggestions"]])
    if contains_personal_data(all_text):                                          # S3
        raise AiValidationError("The summary contains a phone number or email.")
    return result
