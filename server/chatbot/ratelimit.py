from __future__ import annotations

import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter:
    """슬라이딩 윈도우 방식의 간단한 메모리 레이트리밋 (프로세스 단위).

    워커를 여러 개 띄우거나 서버가 여러 대라면 Redis 기반(Flask-Limiter 등)으로 교체해야 한다.
    """

    def __init__(self, limit: int = 20, window_seconds: float = 60.0,
                 clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.window = window_seconds
        self._clock = clock
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = self._clock()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)

            if len(self._hits) > 1000:  # 오래된 키 정리
                for k in [k for k, v in self._hits.items() if not v or now - v[-1] >= self.window]:
                    del self._hits[k]
            return True
