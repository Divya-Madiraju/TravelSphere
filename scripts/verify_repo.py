"""Verify TravelSphere repository integrity, API route mounting, and health checks."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def main() -> None:
    client = TestClient(app)
    health = client.get("/health")
    assert health.status_code == 200, f"Health check failed: {health.status_code}"
    meta = client.get("/api/v1/meta")
    assert meta.status_code == 200, f"Meta check failed: {meta.status_code}"
    schema = client.get("/openapi.json").json()
    path_count = len(schema.get("paths", {}))
    print(f"Health: {health.json()['status']}")
    print(f"OpenAPI paths mounted: {path_count}")
    print(f"Security header nosniff: {health.headers.get('X-Content-Type-Options')}")
    assert path_count >= 90, f"Expected 90+ mounted API paths, found {path_count}"
    print("Verification PASSED")


if __name__ == "__main__":
    main()
