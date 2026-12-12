"""Backup rules used when the AI is off, slow, out of quota or gives a bad answer.

They are simple, free and always work, so the page never breaks:
  - recommendations: score each item by matching tags/words with the profile
  - summaries: count answers and pick the most common ones
"""
import re
from collections import Counter

STOPWORDS = set("""a an the and or but if to of in on at for with by from as is are was were be been i me my we our
you your it its this that these those have has had do does did not no yes so very can will would could should just
also about into than then them they he she his her what which who when where why how all any some more most such
only own same too s t don now am want like really much many there their""".split())


def words(text: str) -> list[str]:
    """Meaningful words of a text (3+ letters, without words like "the" or "and")."""
    return [w for w in re.findall(r"[a-zA-ZÀ-ɏ]{3,}", (text or "").lower()) if w not in STOPWORDS]


# ---------------------------------------------------------------- recommendations (FR-11)

def score_item(profile: dict, item: dict) -> tuple[float, str]:
    """Points: interest match 3, skill match 2, same city 1.5, full -2. Returns (score, reason)."""
    interests = set(profile.get("interests") or [])
    skills = set(profile.get("skills") or [])
    tags = set(item.get("tags") or [])
    text_words = set(words(f"{item.get('title') or item.get('name', '')} {item.get('description', '')}"))
    by_interest = interests & (tags | text_words)
    by_skill = skills & (tags | text_words)
    score = 3 * len(by_interest) + 2 * len(by_skill)
    reasons = []
    if by_interest:
        reasons.append("matches your interests: " + ", ".join(sorted(by_interest)))
    if by_skill:
        reasons.append("uses your skills: " + ", ".join(sorted(by_skill)))
    city = (profile.get("city") or "").strip().lower()
    if city and city in (item.get("location") or "").lower():
        score += 1.5
        reasons.append(f"it's in {profile['city']}")
    if item.get("spots_left") == 0:
        score -= 2
    if not reasons:
        reasons.append("popular with volunteers right now")
    text = "; ".join(reasons)
    return score, text[0].upper() + text[1:] + "."


def recommend(profile: dict, candidates: list[dict], limit: int) -> list[dict]:
    scored = sorted(((score_item(profile, c), c) for c in candidates), key=lambda x: -x[0][0])
    return [{**c, "reason": reason} for (_, reason), c in scored[:limit]]


# ---------------------------------------------------------------- summaries (FR-12)

def summarize(form: dict, question_stats: list[dict], text_answers: dict[str, list[str]],
              interests: list[dict], skills: list[dict], by_status: dict, total: int) -> dict:
    preferences = []
    for q in question_stats:
        opts = q.get("options")
        if opts and q["answered"]:
            top = max(opts, key=lambda o: o["count"])
            tie = sum(1 for o in opts if o["count"] == top["count"]) > 1
            if top["count"] and not tie:
                pct = round(top["count"] / q["answered"] * 100)
                preferences.append(f"\"{top['label']}\" is the most common answer to \"{q['label']}\" ({pct}%).")
        elif q.get("number"):
            n = q["number"]
            preferences.append(f"\"{q['label']}\": average {n['avg']} (from {n['min']:g} to {n['max']:g}).")

    highlights = []
    for label, answers in text_answers.items():
        counts = Counter(w for a in answers for w in set(words(a)))
        common = [w for w, n in counts.most_common(5) if n >= 2]
        if common:
            highlights.append(f"In \"{label}\", people often mention: {', '.join(common)}.")

    accepted = by_status.get("accepted", 0)
    pending = by_status.get("pending", 0)
    overview = (f"{total} volunteer{'s' if total != 1 else ''} applied to \"{form['title']}\". "
                f"{accepted} accepted, {pending} still waiting for review.")
    if interests:
        overview += f" The most shared interest is {interests[0]['label']}."

    suggestions = []
    if pending:
        suggestions.append(f"Review the {pending} pending application{'s' if pending != 1 else ''} so volunteers can plan.")
    if form.get("capacity") and accepted < form["capacity"]:
        suggestions.append(f"{form['capacity'] - accepted} spots are still free. Share the form in your groups.")
    if skills:
        suggestions.append(f"Many applicants know {skills[0]['label']}. Consider giving them matching tasks.")
    return {"overview": overview, "preferences": preferences, "highlights": highlights, "suggestions": suggestions}
