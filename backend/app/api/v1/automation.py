from datetime import date, datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.automation import AutomationWorkflow, Notification, WorkflowRun
from app.models.booking import Booking
from app.models.document import TravelDocument
from app.services.adapters import email_adapter

router = APIRouter(prefix="/automation", tags=["Automation & Notifications"])


class WorkflowCreate(BaseModel):
    name: str
    trigger_event: str
    action_type: str = "notify_email"
    config: dict = Field(default_factory=dict)
    requires_approval: bool = False
    max_retries: int = Field(default=3, ge=1, le=10)


class WorkflowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    trigger_event: str
    action_type: str
    config: dict
    requires_approval: bool
    max_retries: int
    is_active: bool
    runs_count: int


class NotificationCreate(BaseModel):
    title: str
    message: str
    category: str = "system"
    channel: str = "in_app"
    user_id: Optional[str] = None


class NotificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    channel: str
    category: str
    title: str
    message: str
    is_read: bool
    created_at: datetime


@router.get("/notifications", response_model=list[NotificationResponse])
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Notification)
    if user.organization_id and set(user.role_names) != {"traveller"}:
        q = q.filter((Notification.user_id == user.id) | (Notification.organization_id == user.organization_id))
    else:
        q = q.filter(Notification.user_id == user.id)
    return q.order_by(Notification.created_at.desc()).limit(100).all()


@router.post("/notifications", response_model=NotificationResponse, status_code=status.HTTP_201_CREATED)
def send_notification(payload: NotificationCreate, user: User = Depends(require_roles("org_admin", "agency_admin", "agent")), db: Session = Depends(get_db)):
    notif = Notification(
        organization_id=user.organization_id,
        user_id=payload.user_id or user.id,
        channel=payload.channel,
        category=payload.category,
        title=payload.title,
        message=payload.message,
    )
    db.add(notif)
    if payload.channel == "email":
        email_adapter.send(user.email, payload.title, payload.message)
    db.commit()
    db.refresh(notif)
    return notif


@router.patch("/notifications/{notification_id}/read", response_model=NotificationResponse)
def mark_read(notification_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise NotFoundError("Notification", notification_id)
    notif.is_read = True
    db.commit()
    db.refresh(notif)
    return notif


@router.get("/workflows", response_model=list[WorkflowResponse])
def list_workflows(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    return db.query(AutomationWorkflow).filter(AutomationWorkflow.organization_id == org_id).order_by(AutomationWorkflow.created_at.desc()).all()


@router.post("/workflows", response_model=WorkflowResponse, status_code=status.HTTP_201_CREATED)
def create_workflow(payload: WorkflowCreate, user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    wf = AutomationWorkflow(organization_id=org_id, **payload.model_dump())
    db.add(wf)
    db.commit()
    db.refresh(wf)
    return wf


@router.post("/workflows/{workflow_id}/run")
def run_workflow(
    workflow_id: str,
    dry_run: bool = Query(default=False),
    user: User = Depends(require_roles("org_admin", "agency_admin")),
    db: Session = Depends(get_db),
):
    wf = db.query(AutomationWorkflow).filter(AutomationWorkflow.id == workflow_id).first()
    if not wf:
        raise NotFoundError("AutomationWorkflow", workflow_id)
    check_resource_org(user, wf.organization_id)
    if dry_run:
        run_status = "simulated"
        summary = f"Dry-run simulated '{wf.name}' ({wf.trigger_event} -> {wf.action_type})."
    elif wf.requires_approval:
        run_status = "pending_approval"
        summary = f"Workflow '{wf.name}' queued for manager approval."
    else:
        run_status = "succeeded"
        summary = f"Executed '{wf.name}' action '{wf.action_type}' via console/in-app adapter."
        db.add(Notification(organization_id=wf.organization_id, user_id=user.id, category="automation", title=f"Workflow Ran: {wf.name}", message=summary))
        if wf.action_type == "notify_email":
            email_adapter.send(user.email, f"[TravelSphere] {wf.name}", summary)
    wf.runs_count += 1
    run = WorkflowRun(workflow_id=wf.id, status=run_status, attempts=1, summary=summary, executed_at=datetime.now(timezone.utc))
    db.add(run)
    db.commit()
    return {"run_id": run.id, "workflow_id": wf.id, "status": run_status, "summary": summary}


@router.get("/runs")
def list_runs(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    wf_ids = [w.id for w in db.query(AutomationWorkflow).filter(AutomationWorkflow.organization_id == org_id).all()]
    if not wf_ids:
        return []
    rows = db.query(WorkflowRun).filter(WorkflowRun.workflow_id.in_(wf_ids)).order_by(WorkflowRun.created_at.desc()).limit(100).all()
    return [{"id": r.id, "workflow_id": r.workflow_id, "status": r.status, "attempts": r.attempts, "summary": r.summary, "executed_at": str(r.executed_at or "")} for r in rows]


@router.post("/scan-reminders")
def scan_reminders(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    """Scan upcoming check-ins, unpaid bookings, and expiring travel documents to emit alerts."""
    org_id = require_org_access(user, None)
    soon = date.today() + timedelta(days=7)
    upcoming = db.query(Booking).filter(Booking.organization_id == org_id, Booking.status == "confirmed", Booking.travel_start_date.between(date.today(), soon)).all()
    unpaid = db.query(Booking).filter(Booking.organization_id == org_id, Booking.status.in_(["pending", "payment_pending"])).all()
    expiring = db.query(TravelDocument).filter(TravelDocument.organization_id == org_id, TravelDocument.expiry_date.is_not(None), TravelDocument.expiry_date <= date.today() + timedelta(days=90)).all()
    alerts_created = 0
    for b in upcoming:
        db.add(Notification(organization_id=org_id, user_id=b.user_id or user.id, category="reminder", title=f"Upcoming Departure: {b.reference_code}", message=f"Your booking starts on {b.travel_start_date}."))
        alerts_created += 1
    for b in unpaid:
        db.add(Notification(organization_id=org_id, user_id=b.user_id or user.id, category="payment", title=f"Payment Pending: {b.reference_code}", message=f"Outstanding balance: ${round(b.total_amount - b.paid_amount, 2)}."))
        alerts_created += 1
    for d in expiring:
        db.add(Notification(organization_id=org_id, user_id=d.user_id, category="document", title=f"Document Expiring: {d.document_type.title()}", message=f"Document {d.document_number_masked} expires on {d.expiry_date}."))
        alerts_created += 1
    db.commit()
    return {"alerts_created": alerts_created, "upcoming_departures": len(upcoming), "pending_payments": len(unpaid), "expiring_documents": len(expiring)}
