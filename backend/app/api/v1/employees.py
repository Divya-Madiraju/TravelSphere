from datetime import date
from typing import Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, EmailStr, Field
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.employee import AttendanceRecord, Employee, EmployeeTask, LeaveRequest

router = APIRouter(prefix="/employees", tags=["Employee Management"])


class EmployeeCreate(BaseModel):
    full_name: str
    email: EmailStr
    role_title: str = "Travel Consultant"
    department: str = "Sales"
    salary: float = Field(default=0.0, ge=0)
    commission_rate: float = Field(default=5.0, ge=0, le=50)
    sales_total: float = Field(default=0.0, ge=0)
    branch_id: Optional[str] = None
    hire_date: Optional[date] = None


class EmployeeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    full_name: str
    email: str
    role_title: str
    department: str
    salary: float
    commission_rate: float
    sales_total: float
    hire_date: Optional[date] = None
    is_active: bool


class AttendanceCreate(BaseModel):
    employee_id: str
    work_date: date
    status: str = "present"
    shift_name: str = "Day"


class LeaveCreate(BaseModel):
    employee_id: str
    leave_type: str = "annual"
    start_date: date
    end_date: date
    reason: Optional[str] = None


class TaskCreate(BaseModel):
    employee_id: str
    title: str
    due_date: Optional[date] = None
    priority: str = "medium"


@router.get("", response_model=list[EmployeeResponse])
def list_employees(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    return db.query(Employee).filter(Employee.organization_id == org_id, Employee.is_deleted.is_(False)).order_by(Employee.full_name.asc()).all()


@router.post("", response_model=EmployeeResponse, status_code=status.HTTP_201_CREATED)
def create_employee(payload: EmployeeCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    emp = Employee(organization_id=org_id, **payload.model_dump())
    db.add(emp)
    db.commit()
    db.refresh(emp)
    return emp


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
def record_attendance(payload: AttendanceCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rec = AttendanceRecord(organization_id=org_id, **payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "employee_id": rec.employee_id, "work_date": str(rec.work_date), "status": rec.status, "shift_name": rec.shift_name}


@router.post("/leaves", status_code=status.HTTP_201_CREATED)
def request_leave(payload: LeaveCreate, user: User = Depends(require_roles("org_admin", "agency_admin", "agent")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rec = LeaveRequest(organization_id=org_id, **payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "employee_id": rec.employee_id, "leave_type": rec.leave_type, "status": rec.status}


@router.get("/leaves")
def list_leaves(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(LeaveRequest).filter(LeaveRequest.organization_id == org_id).order_by(LeaveRequest.created_at.desc()).all()
    return [
        {"id": r.id, "employee_id": r.employee_id, "leave_type": r.leave_type, "start_date": str(r.start_date), "end_date": str(r.end_date), "status": r.status}
        for r in rows
    ]


@router.patch("/leaves/{leave_id}")
def decide_leave(leave_id: str, new_status: str, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    rec = db.query(LeaveRequest).filter(LeaveRequest.id == leave_id).first()
    if not rec:
        raise NotFoundError("LeaveRequest", leave_id)
    check_resource_org(user, rec.organization_id)
    rec.status = new_status
    db.commit()
    return {"id": rec.id, "status": rec.status}


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def assign_task(payload: TaskCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    task = EmployeeTask(organization_id=org_id, **payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return {"id": task.id, "employee_id": task.employee_id, "title": task.title, "priority": task.priority, "status": task.status}


@router.get("/tasks")
def list_tasks(user: User = Depends(require_roles("org_admin", "agency_admin", "agent")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(EmployeeTask).filter(EmployeeTask.organization_id == org_id).all()
    return [{"id": t.id, "employee_id": t.employee_id, "title": t.title, "priority": t.priority, "status": t.status} for t in rows]
