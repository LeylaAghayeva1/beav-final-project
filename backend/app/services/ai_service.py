"""Run an AI feature safely:  try the model -> check the answer -> otherwise use the backup rules.

    1. If AI is switched off (AI_PROVIDER=rules or no API key) -> backup rules.
    2. Otherwise send the prompt to Nemotron (ai/client.py).
    3. Check the answer with our rules (ai/validation.py).
    4. Any problem (timeout, rate limit, bad JSON, invented item...) -> backup rules (ai/fallback.py).
    5. Record the attempt for monitoring: response time + whether we fell back.

The result always says which one answered: provider = "ai" or "rules".
"""
import logging
import time

from ..ai import fallback, privacy, prompts
from ..ai.client import AiError, OpenRouterClient
from ..ai.validation import validate_recommendations, validate_summary
from ..core.config import settings
from ..monitoring import metrics

log = logging.getLogger("beav.ai")


def default_client() -> OpenRouterClient | None:
    """The real client, or None when AI is switched off (then we go straight to the backup rules)."""
    if not settings.ai_enabled:
        return None
    return OpenRouterClient(
        api_key=settings.openrouter_api_key, base_url=settings.ai_base_url, model=settings.ai_model,
        timeout_seconds=settings.ai_timeout_seconds, reasoning_effort=settings.ai_reasoning_effort,
        app_url=settings.frontend_url,
    )


def _ask(feature: str, client: OpenRouterClient, system: str, user: str, check):
    """Call the model and check the answer. Returns (checked_result, None) or (None, failure_reason)."""
    started = time.perf_counter()
    try:
        reply = client.chat_json(system, user)
        result = check(reply.data)
        metrics.record_ai_call(feature, reply.latency_ms, used_fallback=False)
        return result, None
    except AiError as exc:
        elapsed = (time.perf_counter() - started) * 1000
        # Only the short reason is logged: never the prompt or the provider's message (they could echo user text)
        log.warning("AI %s failed (%s). Using backup rules.", feature, exc.reason)
        metrics.record_ai_call(feature, elapsed, used_fallback=True, reason=exc.reason)
        return None, exc.reason


# ---------------------------------------------------------------- FR-11 recommendations

def recommend(profile: dict, candidates: list[dict], limit: int = 6,
              client: OpenRouterClient | None = None) -> dict:
    """Pick up to `limit` forms/groups for a volunteer, each with a one-sentence reason."""
    if not candidates:
        return {"provider": "rules", "items": [], "fallback_reason": None}
    client = client or default_client()
    reason = "ai_disabled"
    if client:
        system, user = prompts.recommendation_messages(profile, candidates, limit)
        items, reason = _ask("recommendations", client, system, user,
                             lambda data: validate_recommendations(data, candidates, limit))
        if items is not None:
            return {"provider": "ai", "model": client.model, "items": items, "fallback_reason": None}
    return {"provider": "rules", "items": fallback.recommend(profile, candidates, limit), "fallback_reason": reason}


# ---------------------------------------------------------------- FR-12 summaries

def summarize(form: dict, question_stats: list[dict], text_answers: dict[str, list[str]],
              interests: list[dict], skills: list[dict], by_status: dict,
              client: OpenRouterClient | None = None) -> dict:
    """Summary of a form's answers. The numbers (base) are always computed by us, never by the AI."""
    total = sum(v for k, v in by_status.items() if k != "withdrawn")
    base = {"form_title": form["title"], "applications": total, "by_status": by_status,
            "common_interests": interests, "common_skills": skills, "questions": question_stats}
    if total == 0:
        return {**base, "provider": "rules", "fallback_reason": None,
                "overview": "No applications yet, so there is nothing to summarize.",
                "preferences": [], "highlights": [], "suggestions": []}

    args = (form, question_stats, text_answers, interests, skills, by_status, total)
    client = client or default_client()
    reason = "ai_disabled"
    if client:
        # Privacy: volunteers' free text is only sent when switched on, and then only answers
        # that pass the conservative identifier check (see ai/privacy.py)
        free_text = {}
        if settings.ai_send_free_text:
            free_text, dropped = privacy.safe_free_text_answers(text_answers)
            if dropped:
                log.info("AI summary: %d free-text answer(s) not sent (possible personal data).", dropped)
        system, user = prompts.summary_messages(form, question_stats, free_text, interests, skills, by_status, total)
        text, reason = _ask("summary", client, system, user, validate_summary)
        if text is not None:
            return {**base, **text, "provider": "ai", "model": client.model, "fallback_reason": None}
    return {**base, **fallback.summarize(*args), "provider": "rules", "fallback_reason": reason}
