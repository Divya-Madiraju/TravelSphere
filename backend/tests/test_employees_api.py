from datetime import date, timedelta
from fastapi import FastAPI
from fastapi.testclient import TestClient
from app.api.v1.auth import router as auth_router
from app.api.v1.employees import router as emp_router
from app.core.database import get_db
from app.core.exceptions import register_exception_handlers


def test_employee_attendance_leave_and_tasks(test_db):
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(emp_router, prefix="/api/v1")
    app.dependency_overrides[get_db] = lambda: test_db
    c = TestClient(app)

    reg = c.post("/api/v1/auth/register", json={"email": "hr@example.com", "full_name": "HR Lead", "password": "Password123!", "organization_name": "HR Travels"})
    h = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    emp = c.post("/api/v1/employees", json={"full_name": "Carlos Mendez", "email": "carlos@hr.example", "salary": 65000}, headers=h)
    assert emp.status_code == 201
    eid = emp.json()["id"]

    assert c.post("/api/v1/employees/attendance", json={"employee_id": eid, "work_date": str(date.today()), "status": "present"}, headers=h).status_code == 201
    lv = c.post("/api/v1/employees/leaves", json={"employee_id": eid, "start_date": str(date.today()), "end_date": str(date.today() + timedelta(days=3))}, headers=h)
    assert lv.status_code == 201
    assert c.patch(f"/api/v1/employees/leaves/{lv.json()['id']}?new_status=approved", headers=h).json()["status"] == "approved"
    assert c.post("/api/v1/employees/tasks", json={"employee_id": eid, "title": "Follow up corporate RFP"}, headers=h).status_code == 201
