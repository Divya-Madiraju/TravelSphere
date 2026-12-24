from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.automation import router as auto_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_automation_workflows_notifications_and_reminder_scan(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(auto_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "auto@example.com", "full_name": "Ops Auto", "password": "Password123!", "organization_name": "AutoTravels"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    wf = c.post("/api/v1/automation/workflows", json={"name": "Check-in Reminder", "trigger_event": "checkin_48h", "action_type": "notify_email"}, headers=h).json()
    sim = c.post(f"/api/v1/automation/workflows/{wf['id']}/run?dry_run=true", headers=h).json()
    assert sim["status"] == "simulated"
    real = c.post(f"/api/v1/automation/workflows/{wf['id']}/run", headers=h).json()
    assert real["status"] == "succeeded"

    notifs = c.get("/api/v1/automation/notifications", headers=h).json()
    assert len(notifs) == 1
    assert c.patch(f"/api/v1/automation/notifications/{notifs[0]['id']}/read", headers=h).json()["is_read"] is True

    scan = c.post("/api/v1/automation/scan-reminders", headers=h)
    assert scan.status_code == 200
