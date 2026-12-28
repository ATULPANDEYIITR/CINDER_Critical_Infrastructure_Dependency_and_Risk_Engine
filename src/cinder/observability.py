"""Small process-local request metrics for health diagnostics."""
from __future__ import annotations

import threading
import time
from collections import Counter
from typing import Any


class ProcessMetrics:
    """Thread-safe counters; intentionally process-local and reset on restart."""

    def __init__(self) -> None:
        self._started = time.monotonic()
        self._lock = threading.Lock()
        self._requests = 0
        self._server_errors = 0
        self._client_errors = 0
        self._total_duration = 0.0
        self._max_duration = 0.0
        self._status_counts: Counter[str] = Counter()

    def observe(self, status_code: int, duration_seconds: float) -> None:
        duration = max(0.0, duration_seconds)
        with self._lock:
            self._requests += 1
            self._server_errors += int(status_code >= 500)
            self._client_errors += int(400 <= status_code < 500)
            self._total_duration += duration
            self._max_duration = max(self._max_duration, duration)
            self._status_counts[str(status_code)] += 1

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            requests = self._requests
            return {
                "scope": "current_process",
                "uptime_seconds": round(time.monotonic() - self._started, 2),
                "requests_total": requests,
                "client_errors_total": self._client_errors,
                "server_errors_total": self._server_errors,
                "average_duration_ms": round(
                    self._total_duration / requests * 1000, 2
                ) if requests else 0.0,
                "max_duration_ms": round(self._max_duration * 1000, 2),
                "status_counts": dict(sorted(self._status_counts.items())),
            }


PROCESS_METRICS = ProcessMetrics()
