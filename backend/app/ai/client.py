"""Talk to the AI model through OpenRouter.

OpenRouter gives one OpenAI-compatible endpoint for many models. We use
NVIDIA Nemotron 3.5 Super VL (free):  model id  nvidia/nemotron-3.5-super-vl:free

    POST {AI_BASE_URL}/chat/completions
    Authorization: Bearer <OPENROUTER_API_KEY>      <- backend only, never in the React app

This file only knows HOW to call the model and read its answer. It does not
know about forms or volunteers (that is prompts.py) and does not decide what
happens when the call fails (that is services/ai_service.py).
"""
import json
import re
import time
from dataclasses import dataclass

import httpx


class AiError(Exception):
    """The AI call did not give us a usable answer. `reason` is a short code for logs and metrics."""

    def __init__(self, reason: str, message: str = ""):
        super().__init__(message or reason)
        self.reason = reason


@dataclass
class AiReply:
    data: dict          # the JSON object the model returned
    latency_ms: int     # how long the call took
    model: str


def extract_json(text: str) -> dict:
    """Get the JSON object out of the model's text.

    Models sometimes wrap JSON in ```json fences or add a sentence before it,
    so we take the part between the first "{" and the last "}".
    """
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise AiError("bad_json", "The answer did not contain a JSON object.")
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise AiError("bad_json", f"The answer was not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise AiError("bad_json", "The answer was not a JSON object.")
    return data


class OpenRouterClient:
    def __init__(self, api_key: str, base_url: str, model: str, timeout_seconds: float = 25,
                 reasoning_effort: str = "low", app_url: str = "", transport: httpx.BaseTransport | None = None):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.reasoning_effort = reasoning_effort
        self.app_url = app_url
        self._transport = transport  # tests pass a fake transport, so no real network call happens

    def chat_json(self, system: str, user: str, max_tokens: int = 2000) -> AiReply:
        """Send one question, return the JSON answer. Raises AiError on any problem."""
        if not self.api_key:
            raise AiError("not_configured", "OPENROUTER_API_KEY is empty.")
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.2,      # low = more consistent answers
            "max_tokens": max_tokens,
            # Nemotron reasons before answering. Keep the thinking short and don't send it back to us.
            "reasoning": {"effort": self.reasoning_effort, "exclude": True},
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": self.app_url,   # optional: shows our app on OpenRouter's dashboard
            "X-Title": "beav",
        }
        started = time.perf_counter()
        try:
            with httpx.Client(timeout=self.timeout_seconds, transport=self._transport) as http:
                response = http.post(f"{self.base_url}/chat/completions", json=body, headers=headers)
        except httpx.TimeoutException as exc:
            raise AiError("timeout", f"No answer within {self.timeout_seconds} s.") from exc
        except httpx.HTTPError as exc:
            raise AiError("network", str(exc)) from exc
        latency_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code == 429:
            raise AiError("rate_limited", "OpenRouter rate limit reached (free tier: 20/min, 50/day).")
        if response.status_code in (401, 403):
            raise AiError("auth", "OpenRouter rejected the API key.")
        if response.status_code != 200:
            raise AiError("http_error", f"OpenRouter answered HTTP {response.status_code}.")
        try:
            payload = response.json()
            if "error" in payload:  # OpenRouter can report a provider error inside a 200 response
                raise AiError("provider_error", str(payload["error"])[:200])
            content = payload["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise AiError("bad_response", "Unexpected response format from OpenRouter.") from exc
        return AiReply(data=extract_json(content), latency_ms=latency_ms, model=payload.get("model", self.model))
