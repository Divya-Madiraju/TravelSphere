from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.hotel import Hotel
from app.services.hotel_analytics_service import calculate_dynamic_quote, compute_hotel_kpis

router = APIRouter(prefix="/hotel-analytics", tags=["Hotel Analytics"])


@router.get("/{hotel_id}/kpis")
def get_hotel_kpis(
    hotel_id: str,
    window_days: int = Query(default=30, ge=7, le=365),
    user: User = Depends(require_roles("org_admin", "hotel_manager", "agency_admin", "finance_manager")),
    db: Session = Depends(get_db),
):
    hotel = db.query(Hotel).filter(Hotel.id == hotel_id, Hotel.is_deleted.is_(False)).first()
    if not hotel:
        raise NotFoundError("Hotel", hotel_id)
    check_resource_org(user, hotel.organization_id)
    return compute_hotel_kpis(db, hotel, window_days=window_days)


@router.get("/portfolio")
def get_portfolio_kpis(
    window_days: int = Query(default=30, ge=7, le=365),
    user: User = Depends(require_roles("org_admin", "hotel_manager", "finance_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    hotels = db.query(Hotel).filter(Hotel.organization_id == org_id, Hotel.is_deleted.is_(False)).all()
    items = [compute_hotel_kpis(db, h, window_days=window_days) for h in hotels]
    avg_occ = round(sum(i["occupancy_rate"] for i in items) / len(items), 2) if items else 0.0
    avg_adr = round(sum(i["adr"] for i in items) / len(items), 2) if items else 0.0
    avg_revpar = round(sum(i["revpar"] for i in items) / len(items), 2) if items else 0.0
    return {
        "hotel_count": len(items),
        "avg_occupancy_rate": avg_occ,
        "avg_adr": avg_adr,
        "avg_revpar": avg_revpar,
        "hotels": items,
    }


@router.get("/dynamic-quote")
def dynamic_quote(
    base_price: float = Query(gt=0),
    occupancy_pct: float = Query(ge=0, le=100),
    days_to_checkin: int = Query(ge=0, le=365),
    seasonal_multiplier: float = Query(default=1.0, gt=0.2, le=5.0),
    _user: User = Depends(get_current_user),
):
    return calculate_dynamic_quote(base_price, occupancy_pct, days_to_checkin, seasonal_multiplier)
