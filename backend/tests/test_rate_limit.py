from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.core.rate_limit import RateLimitMiddleware, SlidingWindowRateLimiter


def test_sliding_window_limiter_enforces_cap():
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.check("ip-1")[0] is True
    assert limiter.check("ip-1")[0] is True
    allowed, remaining, retry = limiter.check("ip-1")
    assert allowed is False
    assert remaining == 0
    assert retry >= 1
    assert limiter.check("ip-2")[0] is True


def test_rate_limit_middleware_returns_429_and_exempts_health():
    app = FastAPI()
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    app.add_middleware(RateLimitMiddleware, limiter=limiter)

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/ping")
    def ping():
        return {"pong": True}

    client = TestClient(app)
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/health").status_code == 200
    assert client.get("/ping").status_code == 200
    assert client.get("/ping").status_code == 200
    res = client.get("/ping")
    assert res.status_code == 429
    assert res.headers["Retry-After"]
