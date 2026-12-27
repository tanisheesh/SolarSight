"""A limit per visitor, kept in memory.

On a host that runs several copies, each copy counts on its own. The limit then slows a single
visitor down, but it is not a hard cap. Repeated questions are answered by the CDN cache.
"""

import time
from collections import OrderedDict, deque
from collections.abc import Callable
from threading import Lock

HOUR = 3600.0
MAX_VISITORS = 10_000


class HourlyLimit:
    def __init__(self, allowed: int, clock: Callable[[], float] = time.monotonic) -> None:
        self._allowed = allowed
        self._clock = clock
        self._visits: OrderedDict[str, deque[float]] = OrderedDict()
        self._lock = Lock()

    def seconds_to_wait(self, visitor: str) -> int:
        """Count this visit. Returns 0 when it is allowed."""
        now = self._clock()
        with self._lock:
            visits = self._visits.setdefault(visitor, deque())
            self._visits.move_to_end(visitor)
            while len(self._visits) > MAX_VISITORS:
                self._visits.popitem(last=False)
            while visits and now - visits[0] >= HOUR:
                visits.popleft()
            if len(visits) >= self._allowed:
                return int(HOUR - (now - visits[0])) + 1
            visits.append(now)
            return 0
