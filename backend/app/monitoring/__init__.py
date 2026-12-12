"""Monitoring: metrics with thresholds (rules.py), security rules (security.py) and alerts.

    rules.py       what we measure, thresholds and the reason for each threshold
    metrics.py     collects measurements, computes values (p95, rates)
    alerts.py      fires an alert when a value crosses its threshold
    events.py      saves the event + sends it to Telegram and the admins' bell
    security.py    login / invitation / Telegram rules from the proposal
    middleware.py  measures every API request
"""


def reset_all() -> None:
    """Forget all counters (used by tests)."""
    from . import metrics, security

    metrics.reset()
    security.reset()
