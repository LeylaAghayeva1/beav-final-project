"""Security monitoring rules from the proposal (section 4).

| What we watch           | Trigger                                              |
|-------------------------|------------------------------------------------------|
| Duplicate registration  | Telegram ID already linked to another account        |
| Failed logins           | 5 failures for the same account in 15 min (+ lock)   |
| Invalid invitations     | 5 expired/revoked/unknown invitation uses in 10 min  |
| Telegram bot failures   | 3 failed message deliveries in a row                 |
| Backend health          | 3 failed health checks in a row (scripts/healthcheck_monitor.py) |

The numeric system/business/AI metrics (response time, error rate, submission
failures, AI fallback rate, AI response time) live in rules.py + metrics.py.
"""
import threading

from .events import record_event
from .windows import SlidingWindow

failed_logins = SlidingWindow(seconds=15 * 60, threshold=5)
invalid_invites = SlidingWindow(seconds=10 * 60, threshold=5)

_telegram_lock = threading.Lock()
_telegram_failures_in_a_row = 0


def duplicate_registration(telegram_id: str) -> None:
    record_event(
        "WARNING", "duplicate_registration",
        "Duplicate registration attempt detected: Telegram account already registered.",
        {"telegram_id_suffix": str(telegram_id)[-4:]},  # don't store the full ID in logs
    )


def failed_login(username: str) -> bool:
    """Count a failed login. Returns True when the account just hit 5 failures (the caller warns the user)."""
    if failed_logins.hit(username.lower()):
        record_event("ALERT", "failed_logins", "Multiple failed login attempts detected for an account.",
                     {"username": username, "failures": failed_logins.threshold, "window_minutes": 15})
        return True
    return False


def login_locked(username: str) -> bool:
    return failed_logins.count(username.lower()) >= failed_logins.threshold


def successful_login(username: str) -> None:
    failed_logins.clear(username.lower())


def invalid_invitation(reason: str) -> None:
    if invalid_invites.hit("global"):
        record_event("WARNING", "invalid_invitations", "Multiple invalid organization invitation attempts detected.",
                     {"last_reason": reason})


def telegram_delivery(ok: bool) -> None:
    global _telegram_failures_in_a_row
    with _telegram_lock:
        _telegram_failures_in_a_row = 0 if ok else _telegram_failures_in_a_row + 1
        hit = _telegram_failures_in_a_row == 3
    if hit:
        # notify_team=False: the bot itself is failing, so we only log + store it
        record_event("ALERT", "telegram_failures",
                     "Telegram bot service failure: 3 consecutive message delivery attempts failed.",
                     notify_team=False)


def reset() -> None:
    global _telegram_failures_in_a_row
    failed_logins.reset()
    invalid_invites.reset()
    _telegram_failures_in_a_row = 0
