from typing import Any, Optional
from sqlalchemy.orm import Session
from app.models.audit import AuditLog


def record_audit_event(
    db: Session,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    actor_user_id: Optional[str] = None,
    actor_email: Optional[str] = None,
    organization_id: Optional[str] = None,
    ip_address: Optional[str] = None,
    details: Optional[dict[str, Any]] = None,
    summary: Optional[str] = None,
    commit: bool = False,
) -> AuditLog:
    entry = AuditLog(
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        actor_user_id=actor_user_id,
        actor_email=actor_email,
        organization_id=organization_id,
        ip_address=ip_address,
        details=details,
        summary=summary,
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    return entry
