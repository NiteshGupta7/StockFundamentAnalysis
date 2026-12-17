from __future__ import annotations

import json
import time
from collections.abc import Callable
from threading import RLock
from typing import Any

from config.settings import REDIS_URL

try:
    import redis
except ImportError:  # pragma: no cover
    redis = None


class TTLCache:
    """Simple in-memory TTL cache shared across async and sync calls."""

    def __init__(self, ttl_seconds: int = 300):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = RLock()

    def get(self, key: str) -> Any | None:
        with self._lock:
            item = self._store.get(key)
            if item is None:
                return None
            expires_at, value = item
            if time.monotonic() > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._store[key] = (time.monotonic() + self.ttl_seconds, value)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


class RedisTTLCache:
    """Redis-based TTL cache with JSON payloads. Falls back to memory if Redis is unavailable."""

    def __init__(self, ttl_seconds: int = 300, url: str = REDIS_URL):
        self.ttl_seconds = ttl_seconds
        self.client = redis.Redis.from_url(url, decode_responses=True) if redis else None
        self._fallback = TTLCache(ttl_seconds=ttl_seconds)

    def _serialize(self, value: Any) -> str:
        return json.dumps(value, default=str)

    def _deserialize(self, raw: str | None) -> Any | None:
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return raw

    def _use_fallback(self) -> bool:
        if self.client is None:
            return True
        try:
            self.client.ping()
            return False
        except Exception:
            return True

    def get(self, key: str) -> Any | None:
        if self._use_fallback():
            return self._fallback.get(key)
        try:
            raw = self.client.get(key)
            return self._deserialize(raw)
        except Exception:
            return self._fallback.get(key)

    def set(self, key: str, value: Any) -> None:
        if self._use_fallback():
            self._fallback.set(key, value)
            return
        try:
            payload = self._serialize(value)
            self.client.setex(key, self.ttl_seconds, payload)
        except Exception:
            self._fallback.set(key, value)

    def clear(self) -> None:
        try:
            if self.client is not None:
                self.client.flushdb()
        except Exception:
            pass
        self._fallback.clear()


stock_cache = RedisTTLCache(ttl_seconds=600) if redis is not None else TTLCache(ttl_seconds=600)


def cached(ttl_seconds: int = 600):
    def decorator(func: Callable[..., Any]):
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            key = f"{func.__module__}.{func.__name__}:{args}:{sorted(kwargs.items())}"
            cached_value = stock_cache.get(key)
            if cached_value is not None:
                return cached_value
            result = func(*args, **kwargs)
            stock_cache.set(key, result)
            return result

        return wrapper

    return decorator
