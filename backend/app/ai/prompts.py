"""The instructions (prompts) we send to the AI model.

Each function returns (system_message, user_message). We ask for one exact JSON
shape, because the answer is then checked by validation.py before anyone sees it.
"""
import json

from .privacy import safe_candidate, safe_profile, scrub

RECOMMEND_SYSTEM = (
    "You recommend volunteer opportunities (forms) and community groups to one volunteer. "
    "Choose ONLY from the numbered candidate list; never invent items. "
    "Prefer items that match the volunteer's interests, skills and city. "
    "Write each reason as one short, friendly sentence (max 25 words) addressed to the volunteer as 'you'. "
    "Reply with JSON only, no other text, in exactly this shape: "
    '{"items": [{"type": "form" or "group", "id": <candidate id>, "reason": "<sentence>"}]}'
)

SUMMARY_SYSTEM = (
    "You help a volunteer organization understand anonymous registration answers. "
    "Use only the numbers and answers given; never guess personal details about anyone; "
    "never include names, phone numbers or emails. Be concise and practical. "
    "Reply with JSON only, no other text, in exactly this shape: "
    '{"overview": "<2-3 sentences>", "preferences": ["<sentence>", ...], '
    '"highlights": ["<sentence>", ...], "suggestions": ["<sentence>", ...]} '
    "with at most 5 items in each list."
)


def recommendation_messages(profile: dict, candidates: list[dict], limit: int) -> tuple[str, str]:
    """Only allowlisted fields go out: see privacy.PROFILE_FIELDS and privacy.CANDIDATE_FIELDS."""
    listing = [safe_candidate(c) for c in candidates]
    user = (f"Volunteer profile:\n{json.dumps(safe_profile(profile), ensure_ascii=False)}\n\n"
            f"Candidates:\n{json.dumps(listing, ensure_ascii=False)}\n\n"
            f"Return up to {limit} best matches, best first.")
    return RECOMMEND_SYSTEM, user


def summary_messages(form: dict, question_stats: list[dict], free_text: dict[str, list[str]],
                     interests: list[dict], skills: list[dict], by_status: dict, total: int) -> tuple[str, str]:
    """Aggregates only. `free_text` must already be filtered by privacy.safe_free_text_answers
    (it is empty unless AI_SEND_FREE_TEXT=true)."""
    user = (f"Form: {scrub(form['title'], 120)}\nDescription: {scrub(form.get('description', ''), 500)}\n"
            f"Applications: {total}, by status: {json.dumps(by_status)}\n"
            f"Answer statistics: {json.dumps(question_stats, ensure_ascii=False)}\n"
            f"Interests shared by 2+ applicants: {json.dumps(interests, ensure_ascii=False)}\n"
            f"Skills shared by 2+ applicants: {json.dumps(skills, ensure_ascii=False)}\n")
    if free_text:
        user += f"Free-text answers (anonymous, filtered):\n{json.dumps(free_text, ensure_ascii=False)[:8000]}\n"
    else:
        user += "Free-text answers are not shared for privacy; leave \"highlights\" empty.\n"
    user += ("\nWrite: an overview, the main preferences, notable highlights from the free-text answers "
             "(if any), and 2-4 suggestions for the organizers.")
    return SUMMARY_SYSTEM, user
