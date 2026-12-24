from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.models.audit import AuditLog
from app.models.auth import User
from app.services.adapters import map_adapter, weather_adapter

router = APIRouter(prefix="/system", tags=["System & External Adapters"])


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = Query(default=100, ge=1, le=500),
    user: User = Depends(require_roles("org_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if "super_admin" not in user.role_names:
        org_id = require_org_access(user, None)
        q = q.filter(AuditLog.organization_id == org_id)
    rows = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "actor_email": r.actor_email,
            "summary": r.summary,
            "ip_address": r.ip_address,
            "details": r.details,
            "created_at": str(r.created_at),
        }
        for r in rows
    ]


@router.get("/weather")
def weather_preview(city: str = Query(min_length=2), _user: User = Depends(get_current_user)):
    return weather_adapter.get_forecast_summary(city)


@router.get("/geocode")
def geocode_preview(place: str = Query(min_length=2), _user: User = Depends(get_current_user)):
    return map_adapter.geocode(place)
