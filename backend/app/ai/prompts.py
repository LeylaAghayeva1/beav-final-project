"""The instructions (prompts) we send to the AI model.

Each function returns (system_message, user_message). We ask for one exact JSON
shape, because the answer is then checked by validation.py before anyone sees it.
"""
import json

from .privacy import safe_profile, scrub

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
    listing = [{
        "type": c["type"],
        "id": c["id"],
        "title": c.get("title") or c.get("name"),
        "tags": c.get("tags") or [],
        "location": c.get("location", ""),
        "spots_left": c.get("spots_left"),
        "description": scrub(c.get("description") or "", 240),
    } for c in candidates]
    user = (f"Volunteer profile:\n{json.dumps(safe_profile(profile))}\n\n"
            f"Candidates:\n{json.dumps(listing, ensure_ascii=False)}\n\n"
            f"Return up to {limit} best matches, best first.")
    return RECOMMEND_SYSTEM, user


def summary_messages(form: dict, question_stats: list[dict], text_answers: dict[str, list[str]],
                     interests: list[dict], skills: list[dict], by_status: dict, total: int) -> tuple[str, str]:
    cleaned = {label: [scrub(a, 300) for a in answers[:40]] for label, answers in text_answers.items()}
    user = (f"Form: {form['title']}\nDescription: {scrub(form.get('description', ''), 500)}\n"
            f"Applications: {total}, by status: {json.dumps(by_status)}\n"
            f"Answer statistics: {json.dumps(question_stats, ensure_ascii=False)}\n"
            f"Interests shared by 2+ applicants: {json.dumps(interests)}\n"
            f"Skills shared by 2+ applicants: {json.dumps(skills)}\n"
            f"Free-text answers (anonymous):\n{json.dumps(cleaned, ensure_ascii=False)[:8000]}\n\n"
            "Write: an overview, the main preferences, notable highlights from the free-text answers, "
            "and 2-4 suggestions for the organizers.")
    return SUMMARY_SYSTEM, user
