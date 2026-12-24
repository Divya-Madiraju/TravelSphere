from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.models.auth import User
from app.schemas.auth import (
    LoginRequest,
    MFASetupResponse,
    MFAVerifyRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.auth_service import (
    confirm_mfa,
    login_user,
    refresh_tokens,
    register_user,
    revoke_refresh_token,
    serialize_user,
    setup_mfa,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    return register_user(
        db,
        email=payload.email,
        full_name=payload.full_name,
        password=payload.password,
        phone=payload.phone,
        organization_name=payload.organization_name,
        role_name=payload.role,
        ip_address=ip,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    ua = request.headers.get("user-agent")
    return login_user(
        db,
        email=payload.email,
        password=payload.password,
        totp_code=payload.totp_code,
        user_agent=ua,
        ip_address=ip,
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    return refresh_tokens(db, payload.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: RefreshRequest, db: Session = Depends(get_db)):
    revoke_refresh_token(db, payload.refresh_token)
    return None


@router.get("/me", response_model=UserResponse)
def me(user: User = Depends(get_current_user)):
    return serialize_user(user)


@router.post("/mfa/setup", response_model=MFASetupResponse)
def mfa_setup(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return setup_mfa(db, user)


@router.post("/mfa/verify", response_model=UserResponse)
def mfa_verify(payload: MFAVerifyRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return confirm_mfa(db, user, payload.code)
