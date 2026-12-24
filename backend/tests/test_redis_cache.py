import time
from app.core.redis_client import CacheClient


def test_memory_cache_set_get_and_ttl():
    c = CacheClient(enabled=False)
    assert c.backend_name == "memory"
    c.set_json("kpi:exec:org1", {"bookings": 42}, ttl_seconds=60)
    assert c.get_json("kpi:exec:org1") == {"bookings": 42}
    c.set("short", "val", ttl_seconds=1)
    assert c.get("short") == "val"
    time.sleep(1.05)
    assert c.get("short") is None


def test_cache_prefix_invalidation():
    c = CacheClient(enabled=False)
    c.set("analytics:a", "1")
    c.set("analytics:b", "2")
    c.set("other:c", "3")
    removed = c.delete_prefix("analytics:")
    assert removed == 2
    assert c.get("analytics:a") is None
    assert c.get("other:c") == "3"


def test_distributed_lock_prevents_double_acquire():
    c = CacheClient(enabled=False)
    tok1 = c.acquire_lock("booking:room-101:2026-12-25", ttl_seconds=5)
    assert tok1 is not None
    tok2 = c.acquire_lock("booking:room-101:2026-12-25", ttl_seconds=5)
    assert tok2 is None
    assert c.release_lock("booking:room-101:2026-12-25", "wrong-token") is False
    assert c.release_lock("booking:room-101:2026-12-25", tok1) is True
    tok3 = c.acquire_lock("booking:room-101:2026-12-25", ttl_seconds=5)
    assert tok3 is not None
