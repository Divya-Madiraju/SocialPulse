"""Tenant-scoped caching layer supporting Redis with graceful in-memory TTL fallback."""

import json
import threading
import time
from typing import Any

from backend.app.core.config import get_settings


class CacheClient:
    """Thread-safe TTL cache using Redis when available, falling back to memory."""

    def __init__(self) -> None:
        self._memory: dict[str, tuple[float, str]] = {}
        self._lock = threading.Lock()
        self._redis: Any = None
        settings = get_settings()
        if settings.cache_enabled and settings.redis_url:
            try:
                import redis  # type: ignore[import-not-found]

                client = redis.Redis.from_url(settings.redis_url, socket_connect_timeout=0.5, decode_responses=True)
                client.ping()
                self._redis = client
            except Exception:
                self._redis = None

    @property
    def backend_name(self) -> str:
        return "redis" if self._redis is not None else "in_memory"

    def scoped_key(self, org_id: str, namespace: str, key: str) -> str:
        return f"sp:{org_id}:{namespace}:{key}"

    def get(self, key: str) -> Any | None:
        if self._redis is not None:
            try:
                val = self._redis.get(key)
                return json.loads(val) if val is not None else None
            except Exception:
                pass
        with self._lock:
            entry = self._memory.get(key)
            if not entry:
                return None
            expires_at, raw = entry
            if expires_at < time.monotonic():
                self._memory.pop(key, None)
                return None
            return json.loads(raw)

    def set(self, key: str, value: Any, ttl_seconds: int = 120) -> None:
        serialized = json.dumps(value, default=str)
        if self._redis is not None:
            try:
                self._redis.setex(key, ttl_seconds, serialized)
                return
            except Exception:
                pass
        with self._lock:
            self._memory[key] = (time.monotonic() + ttl_seconds, serialized)

    def invalidate_prefix(self, prefix: str) -> None:
        if self._redis is not None:
            try:
                keys = list(self._redis.scan_iter(match=f"{prefix}*"))
                if keys:
                    self._redis.delete(*keys)
            except Exception:
                pass
        with self._lock:
            for k in list(self._memory.keys()):
                if k.startswith(prefix):
                    self._memory.pop(k, None)


cache_client = CacheClient()
