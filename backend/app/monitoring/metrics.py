"""Collect measurements and turn them into metric values.

Measurements are kept in memory (enough for one server; they reset on restart).
Every time something is recorded we check the related rule right away, so an
alert fires the moment a threshold is crossed (see alerts.py).

    record_request()     <- called by the middleware for every API request
    record_submission()  <- called when a volunteer's application succeeds or fails
    record_ai_call()     <- called after every AI attempt (answered or fell back)
    current_values()     <- what the Admin page shows
"""
import math
import threading
import time
from collections import deque

from . import alerts
from .rules import RULES, RULES_BY_KEY

_lock = threading.Lock()
_KEEP_SECONDS = 60 * 60  # keep one hour of measurements

_requests: deque = deque()     # (time, duration_ms, status_code)
_submissions: deque = deque()  # (time, ok)
_ai_calls: deque = deque()     # (time, duration_ms, used_fallback, feature, reason)


def _trim(q: deque, now: float) -> None:
    while q and q[0][0] < now - _KEEP_SECONDS:
        q.popleft()


def _since(q: deque, seconds: int) -> list:
    cutoff = time.time() - seconds
    with _lock:
        return [row for row in q if row[0] >= cutoff]


def p95(values: list[float]) -> float:
    """95th percentile: 95% of the values are at or below this number."""
    ordered = sorted(values)
    return ordered[max(math.ceil(0.95 * len(ordered)) - 1, 0)]


# ---------------------------------------------------------------- record

def record_request(duration_ms: float, status_code: int) -> None:
    now = time.time()
    with _lock:
        _requests.append((now, duration_ms, status_code))
        _trim(_requests, now)
    alerts.check(RULES_BY_KEY["api_latency_p95"], value_of("api_latency_p95"))
    alerts.check(RULES_BY_KEY["api_error_rate"], value_of("api_error_rate"))


def record_submission(ok: bool, reason: str = "") -> None:
    now = time.time()
    with _lock:
        _submissions.append((now, ok))
        _trim(_submissions, now)
    if not ok:
        alerts.check(RULES_BY_KEY["submission_errors"], value_of("submission_errors"), {"last_reason": reason})


def record_ai_call(feature: str, duration_ms: float, used_fallback: bool, reason: str = "") -> None:
    now = time.time()
    with _lock:
        _ai_calls.append((now, duration_ms, used_fallback, feature, reason))
        _trim(_ai_calls, now)
    alerts.check(RULES_BY_KEY["ai_fallback_rate"], value_of("ai_fallback_rate"), {"last_reason": reason})
    alerts.check(RULES_BY_KEY["ai_latency_p95"], value_of("ai_latency_p95"))


# ---------------------------------------------------------------- compute

def value_of(key: str) -> tuple[float | None, int]:
    """(current value, number of samples). Value is None when there is not enough data yet."""
    rule = RULES_BY_KEY[key]
    if key == "api_latency_p95":
        rows = _since(_requests, rule.window_seconds)
        values = [r[1] for r in rows]
    elif key == "api_error_rate":
        rows = _since(_requests, rule.window_seconds)
        values = [100.0 * sum(1 for r in rows if r[2] >= 500) / len(rows)] if rows else []
    elif key == "submission_errors":
        rows = _since(_submissions, rule.window_seconds)
        return float(sum(1 for r in rows if not r[1])), len(rows)
    elif key == "ai_fallback_rate":
        rows = _since(_ai_calls, rule.window_seconds)
        values = [100.0 * sum(1 for r in rows if r[2]) / len(rows)] if rows else []
    elif key == "ai_latency_p95":
        rows = _since(_ai_calls, rule.window_seconds)
        values = [r[1] for r in rows]
    else:
        raise KeyError(key)

    if len(rows) < max(rule.min_samples, 1):
        return None, len(rows)
    value = p95(values) if key.endswith("p95") else values[0]
    return round(value, 1), len(rows)


def current_values() -> list[dict]:
    """Every metric with its value, threshold, reason and status, for the Admin page."""
    out = []
    for rule in RULES:
        value, samples = value_of(rule.key)
        if value is None:
            status = "waiting"  # not enough data yet
        else:
            status = "alert" if value >= rule.threshold else "ok"
        out.append({
            "key": rule.key, "name": rule.name, "category": rule.category, "unit": rule.unit,
            "value": value, "threshold": rule.threshold, "threshold_label": rule.threshold_label(),
            "window": rule.window_label, "samples": samples, "min_samples": rule.min_samples,
            "status": status, "reason": rule.reason, "runbook": f"docs/RUNBOOK.md#{rule.runbook}",
        })
    return out


def ai_summary_numbers() -> dict:
    """Extra AI numbers for the Admin page (last hour)."""
    rows = _since(_ai_calls, _KEEP_SECONDS)
    return {"calls_last_hour": len(rows), "fallbacks_last_hour": sum(1 for r in rows if r[2])}


def reset() -> None:
    with _lock:
        _requests.clear()
        _submissions.clear()
        _ai_calls.clear()
    alerts.reset()
