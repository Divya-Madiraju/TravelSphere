from typing import Optional
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.api.v1.deps import require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.transport import (
    Driver,
    TransferSchedule,
    TransportProvider,
    Vehicle,
    VehicleMaintenanceRecord,
)
from app.schemas.transport import (
    DriverCreate,
    DriverResponse,
    MaintenanceCreate,
    MaintenanceResponse,
    TransferCreate,
    TransferResponse,
    TransportProviderCreate,
    TransportProviderResponse,
    VehicleCreate,
    VehicleResponse,
)

router = APIRouter(prefix="/transport", tags=["Ground Transportation"])


@router.get("/providers", response_model=list[TransportProviderResponse])
def list_providers(
    service_type: Optional[str] = None,
    city: Optional[str] = None,
    db: Session = Depends(get_db),
):
    q = db.query(TransportProvider).filter(TransportProvider.is_deleted.is_(False), TransportProvider.is_active.is_(True))
    if service_type:
        q = q.filter(TransportProvider.service_type == service_type)
    if city:
        q = q.filter(TransportProvider.city.ilike(f"%{city.strip()}%"))
    return q.order_by(TransportProvider.rating.desc()).all()


@router.post("/providers", response_model=TransportProviderResponse, status_code=status.HTTP_201_CREATED)
def create_provider(
    payload: TransportProviderCreate,
    user: User = Depends(require_roles("org_admin", "transport_manager", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    provider = TransportProvider(organization_id=org_id, **payload.model_dump())
    db.add(provider)
    db.commit()
    db.refresh(provider)
    return provider


@router.get("/vehicles", response_model=list[VehicleResponse])
def list_vehicles(provider_id: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Vehicle)
    if provider_id:
        q = q.filter(Vehicle.provider_id == provider_id)
    return q.all()


@router.post("/vehicles", response_model=VehicleResponse, status_code=status.HTTP_201_CREATED)
def create_vehicle(
    payload: VehicleCreate,
    user: User = Depends(require_roles("org_admin", "transport_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    vehicle = Vehicle(organization_id=org_id, **payload.model_dump())
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


@router.post("/vehicles/{vehicle_id}/maintenance", response_model=MaintenanceResponse, status_code=status.HTTP_201_CREATED)
def add_maintenance(
    vehicle_id: str,
    payload: MaintenanceCreate,
    _user: User = Depends(require_roles("org_admin", "transport_manager")),
    db: Session = Depends(get_db),
):
    if not db.query(Vehicle).filter(Vehicle.id == vehicle_id).first():
        raise NotFoundError("Vehicle", vehicle_id)
    rec = VehicleMaintenanceRecord(vehicle_id=vehicle_id, **payload.model_dump())
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


@router.get("/vehicles/{vehicle_id}/maintenance", response_model=list[MaintenanceResponse])
def list_maintenance(vehicle_id: str, db: Session = Depends(get_db)):
    return db.query(VehicleMaintenanceRecord).filter(VehicleMaintenanceRecord.vehicle_id == vehicle_id).order_by(VehicleMaintenanceRecord.service_date.desc()).all()


@router.get("/drivers", response_model=list[DriverResponse])
def list_drivers(provider_id: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(Driver)
    if provider_id:
        q = q.filter(Driver.provider_id == provider_id)
    return q.all()


@router.post("/drivers", response_model=DriverResponse, status_code=status.HTTP_201_CREATED)
def create_driver(
    payload: DriverCreate,
    user: User = Depends(require_roles("org_admin", "transport_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    driver = Driver(organization_id=org_id, **payload.model_dump())
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return driver


@router.get("/transfers", response_model=list[TransferResponse])
def list_transfers(db: Session = Depends(get_db)):
    return db.query(TransferSchedule).order_by(TransferSchedule.pickup_at.asc()).all()


@router.post("/transfers", response_model=TransferResponse, status_code=status.HTTP_201_CREATED)
def schedule_transfer(
    payload: TransferCreate,
    user: User = Depends(require_roles("org_admin", "transport_manager", "agent", "traveller")),
    db: Session = Depends(get_db),
):
    provider = db.query(TransportProvider).filter(TransportProvider.id == payload.provider_id).first()
    if not provider:
        raise NotFoundError("TransportProvider", payload.provider_id)
    org_id = user.organization_id or provider.organization_id
    transfer = TransferSchedule(organization_id=org_id, **payload.model_dump())
    db.add(transfer)
    db.commit()
    db.refresh(transfer)
    return transfer
