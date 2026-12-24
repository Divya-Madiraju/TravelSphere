from typing import Callable, Optional
from fastapi import Depends, Header
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.models.auth import User


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError("Missing Bearer authorization header")
    token = authorization.split(" ", 1)[1].strip()
    payload = decode_token(token, expected_type="access")
    user_id = payload.get("sub")
    if not user_id:
        raise UnauthorizedError("Invalid token subject")
    user = db.query(User).filter(User.id == user_id, User.is_deleted.is_(False)).first()
    if not user or not user.is_active:
        raise UnauthorizedError("Account not found or inactive")
    return user


def get_optional_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    try:
        return get_current_user(authorization=authorization, db=db)
    except UnauthorizedError:
        return None


def require_roles(*allowed_roles: str) -> Callable:
    def _checker(user: User = Depends(get_current_user)) -> User:
        roles = set(user.role_names)
        if "super_admin" in roles:
            return user
        if not roles.intersection(allowed_roles):
            raise ForbiddenError(f"Required role: one of {', '.join(allowed_roles)}")
        return user

    return _checker


def require_org_access(user: User, organization_id: Optional[str]) -> str:
    """Enforce multi-tenant isolation. Super admins may specify target org explicitly."""
    if "super_admin" in user.role_names:
        if organization_id:
            return organization_id
        if user.organization_id:
            return user.organization_id
        raise ForbiddenError("Organization context required")
    if not user.organization_id:
        raise ForbiddenError("User is not associated with an organization")
    if organization_id and organization_id != user.organization_id:
        raise ForbiddenError("Cross-tenant access denied")
    return user.organization_id


def check_resource_org(user: User, resource_org_id: Optional[str]) -> None:
    if "super_admin" in user.role_names:
        return
    if not user.organization_id or resource_org_id != user.organization_id:
        raise ForbiddenError("Resource belongs to another organization")
