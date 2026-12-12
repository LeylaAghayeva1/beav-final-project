"""The monitoring metrics: what we measure, the alert threshold, and WHY that threshold.

This table is the single source of truth. The Admin page, the alert messages and
docs/MONITORING.md all show these same values.

Comparison: an alert fires when `value >= threshold` ("at or above").
min_samples: below this many measurements we wait instead of alerting
(1 slow request out of 2 is not a trend).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class MetricRule:
    key: str              # also the event "kind" saved when the alert fires
    name: str             # human name shown on the Admin page
    category: str         # system | business | ai
    unit: str             # "ms", "%", "failures"
    threshold: float
    window_seconds: int
    min_samples: int
    reason: str           # one sentence: why this threshold
    runbook: str          # section in docs/RUNBOOK.md with the response steps

    @property
    def window_label(self) -> str:
        minutes = self.window_seconds // 60
        return f"last {minutes} min" if minutes >= 1 else f"last {self.window_seconds} s"

    def threshold_label(self) -> str:
        """e.g. ">= 1000 ms", ">= 5%", ">= 5 failures"."""
        return f">= {self.threshold:g}{format_unit(self.unit)}"


def format_unit(unit: str) -> str:
    return "%" if unit == "%" else f" {unit}"


RULES: list[MetricRule] = [
    # ---------------------------------------------------------------- system
    MetricRule(
        key="api_latency_p95", name="API response time (p95)", category="system", unit="ms",
        threshold=1000, window_seconds=5 * 60, min_samples=20,
        reason="When 1 in 20 requests takes a second or more, pages start to feel broken; "
               "our normal p95 on a laptop is under 100 ms, so 1000 ms means something is really wrong.",
        runbook="api-response-time-p95",
    ),
    MetricRule(
        key="api_error_rate", name="API server error rate (5xx)", category="system", unit="%",
        threshold=5, window_seconds=5 * 60, min_samples=20,
        reason="5xx errors are our bugs or crashes, not user mistakes; more than 1 failing request "
               "in 20 means a feature is broken for many people at once.",
        runbook="api-server-error-rate",
    ),
    # ---------------------------------------------------------------- business
    MetricRule(
        key="submission_errors", name="Failed applications per minute", category="business", unit="failures",
        threshold=5, window_seconds=60, min_samples=0,
        reason="Applications are the core of beav; one or two failures are normal typos, but 5 in one minute "
               "means volunteers are blocked from applying (proposal rule).",
        runbook="failed-applications",
    ),
    # ---------------------------------------------------------------- AI
    MetricRule(
        key="ai_fallback_rate", name="AI fallback rate", category="ai", unit="%",
        threshold=25, window_seconds=15 * 60, min_samples=4,
        reason="The free model allows 20 requests/min and 50/day; one slow answer can happen, but when "
               "1 in 4 answers comes from the backup rules the AI is down or out of quota.",
        runbook="ai-fallback-rate",
    ),
    MetricRule(
        key="ai_latency_p95", name="AI response time (p95)", category="ai", unit="ms",
        threshold=10000, window_seconds=15 * 60, min_samples=4,
        reason="Users wait on the page while the AI answers; most people give up after about 10 seconds, "
               "so slower answers make the AI feature useless even when it works.",
        runbook="ai-response-time-p95",
    ),
]

RULES_BY_KEY = {r.key: r for r in RULES}
