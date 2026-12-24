from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError
from app.models.auth import User
from app.models.organization import Agency, Branch, Organization, OrganizationSetting
from app.schemas.organization import (
    AgencyCreate,
    AgencyResponse,
    BranchCreate,
    BranchResponse,
    OrganizationCreate,
    OrganizationResponse,
    OrgSettingResponse,
    OrgSettingUpsert,
)

router = APIRouter(prefix="/organizations", tags=["Organizations & Agencies"])


@router.get("/current", response_model=OrganizationResponse)
def get_current_organization(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, user.organization_id)
    org = db.query(Organization).filter(Organization.id == org_id, Organization.is_deleted.is_(False)).first()
    if not org:
        raise NotFoundError("Organization", org_id)
    return org


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
def create_organization(
    payload: OrganizationCreate,
    user: User = Depends(require_roles("super_admin")),
    db: Session = Depends(get_db),
):
    if db.query(Organization).filter(Organization.slug == payload.slug).first():
        raise ConflictError(f"Organization slug '{payload.slug}' already exists")
    org = Organization(**payload.model_dump())
    db.add(org)
    db.flush()
    record_audit_event(
        db,
        action="organization.created",
        resource_type="organization",
        resource_id=org.id,
        actor_user_id=user.id,
        actor_email=user.email,
        organization_id=org.id,
    )
    db.commit()
    db.refresh(org)
    return org


@router.get("/agencies", response_model=list[AgencyResponse])
def list_agencies(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    return (
        db.query(Agency)
        .filter(Agency.organization_id == org_id, Agency.is_deleted.is_(False))
        .order_by(Agency.name.asc())
        .all()
    )


@router.post("/agencies", response_model=AgencyResponse, status_code=status.HTTP_201_CREATED)
def create_agency(
    payload: AgencyCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    dup = (
        db.query(Agency)
        .filter(Agency.organization_id == org_id, Agency.code == payload.code, Agency.is_deleted.is_(False))
        .first()
    )
    if dup:
        raise ConflictError(f"Agency code '{payload.code}' already exists in this organization")
    agency = Agency(organization_id=org_id, **payload.model_dump())
    db.add(agency)
    db.flush()
    record_audit_event(
        db,
        action="agency.created",
        resource_type="agency",
        resource_id=agency.id,
        actor_user_id=user.id,
        actor_email=user.email,
        organization_id=org_id,
    )
    db.commit()
    db.refresh(agency)
    return agency


@router.get("/branches", response_model=list[BranchResponse])
def list_branches(
    agency_id: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    q = db.query(Branch).filter(Branch.organization_id == org_id, Branch.is_deleted.is_(False))
    if agency_id:
        q = q.filter(Branch.agency_id == agency_id)
    return q.order_by(Branch.name.asc()).all()


@router.post("/branches", response_model=BranchResponse, status_code=status.HTTP_201_CREATED)
def create_branch(
    payload: BranchCreate,
    user: User = Depends(require_roles("org_admin", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    agency = db.query(Agency).filter(Agency.id == payload.agency_id, Agency.is_deleted.is_(False)).first()
    if not agency:
        raise NotFoundError("Agency", payload.agency_id)
    check_resource_org(user, agency.organization_id)
    branch = Branch(organization_id=org_id, **payload.model_dump())
    db.add(branch)
    db.commit()
    db.refresh(branch)
    return branch


@router.get("/settings", response_model=list[OrgSettingResponse])
def list_settings(
    user: User = Depends(require_roles("org_admin", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    return db.query(OrganizationSetting).filter(OrganizationSetting.organization_id == org_id).all()


@router.put("/settings", response_model=OrgSettingResponse)
def upsert_setting(
    payload: OrgSettingUpsert,
    user: User = Depends(require_roles("org_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    setting = (
        db.query(OrganizationSetting)
        .filter(OrganizationSetting.organization_id == org_id, OrganizationSetting.key == payload.key)
        .first()
    )
    if setting:
        setting.value = payload.value
        setting.description = payload.description
    else:
        setting = OrganizationSetting(organization_id=org_id, **payload.model_dump())
        db.add(setting)
    db.commit()
    db.refresh(setting)
    return setting
