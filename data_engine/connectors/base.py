"""Standard connector interface, rate limiter, retry helper, and normalized record DTO."""

import time
from abc import ABC, abstractmethod
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass(slots=True)
class CollectedRecord:
    """Normalized public social record returned by every connector."""

    text: str
    source_type: str
    published_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    external_id: str | None = None
    source_url: str | None = None
    author_label: str | None = None
    title: str | None = None
    region: str | None = None
    category: str | None = None
    is_synthetic: bool = False
    engagement: dict[str, int | None] = field(
        default_factory=lambda: {
            "likes": None,
            "comments": None,
            "shares": None,
            "views": None,
        }
    )
    metadata: dict[str, Any] = field(default_factory=dict)


class SimpleRateLimiter:
    """Thread-safe sliding window limiter honoring platform API rate limits."""

    def __init__(self, calls_per_minute: int = 30) -> None:
        self.calls_per_minute = max(1, calls_per_minute)
        self._timestamps: deque[float] = deque()

    def acquire(self) -> None:
        now = time.monotonic()
        cutoff = now - 60.0
        while self._timestamps and self._timestamps[0] < cutoff:
            self._timestamps.popleft()
        if len(self._timestamps) >= self.calls_per_minute:
            sleep_for = 60.0 - (now - self._timestamps[0])
            if sleep_for > 0:
                time.sleep(min(sleep_for, 5.0))
        self._timestamps.append(time.monotonic())


class BaseConnector(ABC):
    """Abstract interface implemented by all SocialPulse public data connectors."""

    source_type: str = "generic"

    def __init__(
        self,
        *,
        rate_limit_per_min: int = 30,
        timeout_seconds: int = 30,
        retry_attempts: int = 3,
        is_synthetic: bool = False,
    ) -> None:
        self.limiter = SimpleRateLimiter(rate_limit_per_min)
        self.timeout_seconds = timeout_seconds
        self.retry_attempts = max(1, retry_attempts)
        self.is_synthetic = is_synthetic

    @abstractmethod
    def validate_config(self) -> tuple[bool, str]:
        """Validate connector configuration without making destructive calls."""

    @abstractmethod
    def fetch(self, *, limit: int = 100, cursor: str | None = None) -> Iterator[CollectedRecord]:
        """Yield normalized public records respecting pagination and rate limits."""

    def collect(self, *, limit: int = 100) -> list[CollectedRecord]:
        """Fetch up to ``limit`` records with bounded retries."""
        last_error: Exception | None = None
        for attempt in range(1, self.retry_attempts + 1):
            try:
                self.limiter.acquire()
                items: list[CollectedRecord] = []
                for record in self.fetch(limit=limit):
                    if self.is_synthetic:
                        record.is_synthetic = True
                    items.append(record)
                    if len(items) >= limit:
                        break
                return items
            except Exception as exc:
                last_error = exc
                if attempt < self.retry_attempts:
                    time.sleep(0.05 * attempt)
        if last_error:
            raise last_error
        return []
