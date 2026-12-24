import json
import threading
import time
import uuid
from typing import Any, Optional
from app.core.config import settings

try:
    import redis  # type: ignore
except ImportError:  # pragma: no cover
    redis = None


class CacheClient:
    """Redis cache & lightweight distributed lock adapter with safe in-memory fallback."""

    def __init__(self, redis_url: Optional[str] = None, enabled: bool = False) -> None:
        self._lock = threading.RLock()
        self._memory: dict[str, tuple[str, float]] = {}
        self._locks: dict[str, tuple[str, float]] = {}
        self._client = None
        if enabled and redis is not None and redis_url:
            try:
                client = redis.from_url(redis_url, decode_responses=True, socket_connect_timeout=1.5)
                client.ping()
                self._client = client
            except Exception:
                self._client = None

    @property
    def backend_name(self) -> str:
        return "redis" if self._client is not None else "memory"

    def get(self, key: str) -> Optional[str]:
        if self._client is not None:
            return self._client.get(key)
        with self._lock:
            item = self._memory.get(key)
            if not item:
                return None
            value, expires_at = item
            if expires_at and time.time() > expires_at:
                del self._memory[key]
                return None
            return value

    def set(self, key: str, value: str, ttl_seconds: int = 300) -> None:
        if self._client is not None:
            self._client.setex(key, ttl_seconds, value)
            return
        with self._lock:
            expires_at = time.time() + ttl_seconds if ttl_seconds > 0 else 0.0
            self._memory[key] = (value, expires_at)

    def get_json(self, key: str) -> Optional[Any]:
        raw = self.get(key)
        if raw is None:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None

    def set_json(self, key: str, payload: Any, ttl_seconds: int = 300) -> None:
        self.set(key, json.dumps(payload, default=str), ttl_seconds=ttl_seconds)

    def delete(self, key: str) -> None:
        if self._client is not None:
            self._client.delete(key)
            return
        with self._lock:
            self._memory.pop(key, None)

    def delete_prefix(self, prefix: str) -> int:
        if self._client is not None:
            keys = list(self._client.scan_iter(match=f"{prefix}*"))
            if keys:
                self._client.delete(*keys)
            return len(keys)
        with self._lock:
            matching = [k for k in self._memory if k.startswith(prefix)]
            for k in matching:
                del self._memory[k]
            return len(matching)

    def acquire_lock(self, name: str, ttl_seconds: int = 10) -> Optional[str]:
        """Acquire a short-lived lock token for concurrent booking protection."""
        token = str(uuid.uuid4())
        lock_key = f"lock:{name}"
        if self._client is not None:
            ok = self._client.set(lock_key, token, nx=True, ex=ttl_seconds)
            return token if ok else None
        now = time.time()
        with self._lock:
            existing = self._locks.get(lock_key)
            if existing and existing[1] > now:
                return None
            self._locks[lock_key] = (token, now + ttl_seconds)
            return token

    def release_lock(self, name: str, token: str) -> bool:
        lock_key = f"lock:{name}"
        if self._client is not None:
            script = (
                "if redis.call('get', KEYS[1]) == ARGV[1] then "
                "return redis.call('del', KEYS[1]) else return 0 end"
            )
            return bool(self._client.eval(script, 1, lock_key, token))
        with self._lock:
            existing = self._locks.get(lock_key)
            if existing and existing[0] == token:
                del self._locks[lock_key]
                return True
            return False

    def clear(self) -> None:
        if self._client is not None:
            return
        with self._lock:
            self._memory.clear()
            self._locks.clear()


cache_client = CacheClient(redis_url=settings.REDIS_URL, enabled=settings.ENABLE_REDIS)
