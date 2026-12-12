"""A small helper that counts things inside a sliding time window.

Example: "how many failed logins did this account have in the last 15 minutes?"
"""
import threading
import time
from collections import defaultdict, deque

_lock = threading.Lock()


class SlidingWindow:
    def __init__(self, seconds: int, threshold: int):
        self.seconds = seconds
        self.threshold = threshold
        self._events: dict[str, deque] = defaultdict(deque)
        self._last_alert: dict[str, float] = {}

    def _trim(self, q: deque, now: float) -> None:
        while q and q[0] < now - self.seconds:
            q.popleft()

    def hit(self, key: str) -> bool:
        """Add one event. Returns True when the threshold is reached (at most once per window)."""
        now = time.time()
        with _lock:
            q = self._events[key]
            q.append(now)
            self._trim(q, now)
            if len(q) >= self.threshold and now - self._last_alert.get(key, 0) > self.seconds:
                self._last_alert[key] = now
                return True
        return False

    def count(self, key: str) -> int:
        now = time.time()
        with _lock:
            q = self._events[key]
            self._trim(q, now)
            return len(q)

    def clear(self, key: str) -> None:
        with _lock:
            self._events.pop(key, None)

    def reset(self) -> None:
        with _lock:
            self._events.clear()
            self._last_alert.clear()
