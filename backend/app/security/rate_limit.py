"""Lightweight thread-safe sliding-window in-memory rate limiter."""

import threading
import time
from collections import defaultdict, deque


class SlidingWindowRateLimiter:
    """Per-key sliding-window rate limiter suitable for single-process deployment."""

    def __init__(self, max_buckets: int = 2048) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._max_buckets = max_buckets

    def check(self, key: str, limit: int, window_seconds: int = 60) -> tuple[bool, int]:
        """Record an event if under limit. Returns (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            if len(self._events) > self._max_buckets:
                stale_keys = [
                    k for k, dq in self._events.items() if not dq or dq[-1] <= cutoff
                ]
                for stale_key in stale_keys:
                    del self._events[stale_key]

            dq = self._events[key]
            while dq and dq[0] <= cutoff:
                dq.popleft()

            if len(dq) >= limit:
                retry_after = max(1, int(window_seconds - (now - dq[0])))
                return False, retry_after

            dq.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


rate_limiter = SlidingWindowRateLimiter()
