import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from sqlalchemy.orm import Session
from app.core.audit import record_audit_event
from app.core.config import settings
from app.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError, ValidationDomainError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_totp_secret,
    hash_password,
    verify_password,
    verify_totp,
)
from app.models.auth import MFAConfig, Permission, Role, User, UserSession
from app.models.organization import Organization

SYSTEM_ROLES: list[tuple[str, str, list[str]]] = [
    ("super_admin", "Super Administrator", ["*"]),
    ("org_admin", "Organization Administrator", ["org:*", "bookings:*", "hotels:*", "tours:*", "finance:*", "crm:*", "analytics:*", "ml:*", "automation:*", "users:*", "documents:*", "suppliers:*", "employees:*"]),
    ("agency_admin", "Agency Administrator", ["bookings:*", "crm:*", "tours:*", "hotels:read", "finance:read", "analytics:read", "agents:*", "documents:*"]),
    ("hotel_manager", "Hotel Manager", ["hotels:*", "bookings:read", "analytics:read", "finance:read"]),
    ("tour_operator", "Tour Operator", ["tours:*", "itineraries:*", "destinations:*", "bookings:read", "suppliers:read"]),
    ("transport_manager", "Transport Manager", ["transport:*", "flights:*", "bookings:read"]),
    ("finance_manager", "Finance Manager", ["finance:*", "payments:*", "suppliers:read", "analytics:read"]),
    ("agent", "Travel Agent", ["bookings:read", "bookings:create", "bookings:update", "crm:*", "itineraries:*", "hotels:read", "tours:read", "flights:read"]),
    ("corporate_admin", "Corporate Travel Admin", ["corporate:*", "bookings:*", "itineraries:*", "analytics:read"]),
    ("traveller", "Traveller", ["bookings:own", "itineraries:own", "documents:own", "payments:own", "support:own"]),
]


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def ensure_system_roles(db: Session) -> dict[str, Role]:
    """Idempotently seed standard RBAC roles and wildcard permissions."""
    existing_roles = {r.name: r for r in db.query(Role).all()}
    existing_perms = {p.code: p for p in db.query(Permission).all()}
    created = False
    for name, display, perm_codes in SYSTEM_ROLES:
        if name not in existing_roles:
            role = Role(name=name, display_name=display, is_system=True)
            db.add(role)
            existing_roles[name] = role
            created = True
        role = existing_roles[name]
        role_codes = {p.code for p in role.permissions}
        for code in perm_codes:
            if code not in existing_perms:
                perm = Permission(code=code, module=code.split(":")[0], description=f"Permission {code}")
                db.add(perm)
                existing_perms[code] = perm
                created = True
            if code not in role_codes:
                role.permissions.append(existing_perms[code])
                created = True
    if created:
        db.commit()
    return existing_roles


def serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "phone": user.phone,
        "organization_id": user.organization_id,
        "is_active": user.is_active,
        "is_verified": user.is_verified,
        "mfa_enabled": user.mfa_enabled,
        "last_login_at": user.last_login_at,
        "roles": user.role_names,
    }


def _issue_session_tokens(
    db: Session,
    user: User,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> dict:
    session = UserSession(
        user_id=user.id,
        refresh_token_hash="pending",
        user_agent=user_agent,
        ip_address=ip_address,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)
    db.flush()
    access = create_access_token(user.id, organization_id=user.organization_id, roles=user.role_names)
    refresh = create_refresh_token(user.id, session_id=session.id)
    session.refresh_token_hash = _hash_token(refresh)
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": serialize_user(user),
    }


def register_user(
    db: Session,
    email: str,
    full_name: str,
    password: str,
    phone: Optional[str] = None,
    organization_name: Optional[str] = None,
    role_name: str = "traveller",
    ip_address: Optional[str] = None,
) -> dict:
    norm_email = email.strip().lower()
    if db.query(User).filter(User.email == norm_email).first():
        raise ConflictError("An account with this email already exists")

    roles_map = ensure_system_roles(db)
    # Self-registration prevents elevating directly to super_admin
    if role_name == "super_admin":
        raise ForbiddenError("Cannot self-register as super_admin")
    assigned_role = roles_map.get(role_name) or roles_map["traveller"]

    org_id: Optional[str] = None
    if organization_name:
        slug_base = "".join(ch if ch.isalnum() else "-" for ch in organization_name.lower()).strip("-")
        slug = slug_base or f"org-{secrets.token_hex(4)}"
        if db.query(Organization).filter(Organization.slug == slug).first():
            slug = f"{slug}-{secrets.token_hex(3)}"
        org = Organization(name=organization_name.strip(), slug=slug)
        db.add(org)
        db.flush()
        org_id = org.id
        if role_name == "traveller":
            assigned_role = roles_map["org_admin"]

    user = User(
        organization_id=org_id,
        email=norm_email,
        full_name=full_name.strip(),
        password_hash=hash_password(password),
        phone=phone,
        is_active=True,
        roles=[assigned_role],
    )
    db.add(user)
    db.flush()
    record_audit_event(
        db,
        action="auth.register",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        actor_email=user.email,
        organization_id=org_id,
        ip_address=ip_address,
        summary=f"Registered account with role {assigned_role.name}",
    )
    return _issue_session_tokens(db, user, ip_address=ip_address)


def login_user(
    db: Session,
    email: str,
    password: str,
    totp_code: Optional[str] = None,
    user_agent: Optional[str] = None,
    ip_address: Optional[str] = None,
) -> dict:
    user = db.query(User).filter(User.email == email.strip().lower(), User.is_deleted.is_(False)).first()
    if not user or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password")
    if not user.is_active:
        raise ForbiddenError("Account is disabled")
    if user.mfa_enabled:
        cfg = db.query(MFAConfig).filter(MFAConfig.user_id == user.id, MFAConfig.is_confirmed.is_(True)).first()
        if cfg:
            if not totp_code or not verify_totp(cfg.secret, totp_code):
                raise UnauthorizedError("Valid MFA verification code is required")
    record_audit_event(
        db,
        action="auth.login",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        actor_email=user.email,
        organization_id=user.organization_id,
        ip_address=ip_address,
    )
    return _issue_session_tokens(db, user, user_agent=user_agent, ip_address=ip_address)


def refresh_tokens(db: Session, refresh_token: str) -> dict:
    payload = decode_token(refresh_token, expected_type="refresh")
    session_id = payload.get("sid")
    user_id = payload.get("sub")
    session = db.query(UserSession).filter(UserSession.id == session_id, UserSession.user_id == user_id).first()
    if not session or session.is_revoked:
        raise UnauthorizedError("Refresh session is invalid or revoked")
    if session.refresh_token_hash != _hash_token(refresh_token):
        raise UnauthorizedError("Refresh token mismatch")
    expires_at = session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise UnauthorizedError("Refresh session has expired")
    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if not user:
        raise UnauthorizedError("User not found or inactive")
    session.is_revoked = True
    return _issue_session_tokens(db, user, user_agent=session.user_agent, ip_address=session.ip_address)


def revoke_refresh_token(db: Session, refresh_token: str) -> None:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except UnauthorizedError:
        return
    session = db.query(UserSession).filter(UserSession.id == payload.get("sid")).first()
    if session:
        session.is_revoked = True
        db.commit()


def setup_mfa(db: Session, user: User) -> dict:
    secret = generate_totp_secret()
    recovery = [secrets.token_hex(4).upper() for _ in range(6)]
    cfg = db.query(MFAConfig).filter(MFAConfig.user_id == user.id).first()
    if cfg:
        cfg.secret = secret
        cfg.is_confirmed = False
        cfg.recovery_codes = ",".join(recovery)
    else:
        cfg = MFAConfig(user_id=user.id, secret=secret, is_confirmed=False, recovery_codes=",".join(recovery))
        db.add(cfg)
    db.commit()
    uri = f"otpauth://totp/TravelSphere:{user.email}?secret={secret}&issuer=TravelSphere"
    return {"secret": secret, "otpauth_uri": uri, "recovery_codes": recovery}


def confirm_mfa(db: Session, user: User, code: str) -> dict:
    cfg = db.query(MFAConfig).filter(MFAConfig.user_id == user.id).first()
    if not cfg:
        raise ValidationDomainError("MFA setup has not been initiated")
    if not verify_totp(cfg.secret, code):
        raise ValidationDomainError("Invalid TOTP verification code")
    cfg.is_confirmed = True
    user.mfa_enabled = True
    record_audit_event(
        db,
        action="auth.mfa_enabled",
        resource_type="user",
        resource_id=user.id,
        actor_user_id=user.id,
        actor_email=user.email,
        organization_id=user.organization_id,
    )
    db.commit()
    return serialize_user(user)
