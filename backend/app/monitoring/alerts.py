"""Decide when a metric alert fires, and write the alert message.

The message always says WHICH metric, its VALUE, the THRESHOLD and where the
response steps are, e.g.

    [ALERT] Failed applications per minute = 5 failures (threshold >= 5 failures, last 1 min).
    What to do: docs/RUNBOOK.md#failed-applications

Each rule fires at most once per its time window (no alert spam).
"""
import threading
import time

from .events import record_event
from .rules import MetricRule, format_unit

_lock = threading.Lock()
_last_fired: dict[str, float] = {}


def format_message(rule: MetricRule, value: float) -> str:
    return (f"{rule.name} = {value:g}{format_unit(rule.unit)} (threshold {rule.threshold_label()}, {rule.window_label}). "
            f"What to do: docs/RUNBOOK.md#{rule.runbook}")


def check(rule: MetricRule, measured: tuple[float | None, int], extra: dict | None = None) -> bool:
    """Fire an alert if the value is at/above the threshold. Returns True if an alert was sent."""
    value, samples = measured
    if value is None or value < rule.threshold:
        return False
    now = time.time()
    with _lock:
        if now - _last_fired.get(rule.key, 0) < rule.window_seconds:
            return False  # already alerted for this window
        _last_fired[rule.key] = now
    record_event("ALERT", rule.key, format_message(rule, value), {
        "metric": rule.key, "value": value, "threshold": rule.threshold, "unit": rule.unit,
        "window": rule.window_label, "samples": samples, **(extra or {}),
    })
    return True


def reset() -> None:
    with _lock:
        _last_fired.clear()
