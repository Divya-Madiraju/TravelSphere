from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.models.auth import User
from app.models.booking import Booking
from app.models.crm import Customer
from app.models.destination import Destination, DestinationReview
from app.models.hotel import Hotel, HotelReview
from app.models.tour import TourPackage, TourReview
from app.services.hotel_analytics_service import calculate_dynamic_quote, compute_hotel_kpis
from app.services.ml_engine import (
    analyze_reviews_sentiment,
    detect_booking_fraud_anomalies,
    forecast_demand_and_revenue,
    predict_customer_churn_and_clv,
    recommend_items,
)

router = APIRouter(prefix="/ml", tags=["AI & Machine Learning Intelligence"])


def _monthly_series_from_db(db: Session, org_id: str) -> list[dict]:
    bookings = db.query(Booking).filter(Booking.organization_id == org_id, Booking.is_deleted.is_(False)).all()
    buckets: dict[str, dict] = {}
    for b in bookings:
        ym = b.created_at.strftime("%Y-%m") if b.created_at else "2026-12"
        entry = buckets.setdefault(ym, {"month": ym, "bookings": 0.0, "revenue": 0.0})
        entry["bookings"] += 1.0
        if b.status not in {"cancelled", "failed", "refunded"}:
            entry["revenue"] += float(b.total_amount)
    return [buckets[k] for k in sorted(buckets.keys())]


@router.get("/forecast/demand")
def demand_forecast(
    horizon_months: int = Query(default=6, ge=1, le=24),
    user: User = Depends(require_roles("org_admin", "agency_admin", "finance_manager", "hotel_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    return forecast_demand_and_revenue(_monthly_series_from_db(db, org_id), horizon_months=horizon_months, target_key="bookings")


@router.get("/forecast/revenue")
def revenue_forecast(
    horizon_months: int = Query(default=6, ge=1, le=24),
    user: User = Depends(require_roles("org_admin", "agency_admin", "finance_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    return forecast_demand_and_revenue(_monthly_series_from_db(db, org_id), horizon_months=horizon_months, target_key="revenue")


@router.get("/recommendations")
def personalized_recommendations(
    interests: str = Query(default="cultural beach adventure"),
    budget_tier: str = Query(default="mid_range"),
    top_k: int = Query(default=6, ge=1, le=20),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = [p.strip() for p in interests.replace(",", " ").split() if p.strip()]
    catalog = []
    for d in db.query(Destination).filter(Destination.is_deleted.is_(False)).all():
        catalog.append({
            "id": d.id,
            "type": "destination",
            "name": d.name,
            "category": d.category,
            "description": d.description,
            "best_season": d.best_season,
            "price": d.average_daily_budget,
            "rating": d.rating,
            "popularity_score": d.popularity_score,
            "is_sandbox": d.is_sandbox,
        })
    for t in db.query(TourPackage).filter(TourPackage.is_deleted.is_(False)).all():
        catalog.append({
            "id": t.id,
            "type": "tour",
            "name": t.title,
            "category": t.category,
            "description": t.description,
            "best_season": "year_round",
            "price": t.base_price / max(1, t.duration_days),
            "rating": t.rating,
            "popularity_score": 80.0,
            "is_sandbox": t.is_sandbox,
        })
    return {"interests": prefs, "budget_tier": budget_tier, "recommendations": recommend_items(prefs, budget_tier, catalog, top_k=top_k)}


@router.get("/pricing/recommendations")
def dynamic_pricing_recommendations(
    user: User = Depends(require_roles("org_admin", "hotel_manager", "agency_admin", "finance_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    hotels = db.query(Hotel).filter(Hotel.organization_id == org_id, Hotel.is_deleted.is_(False)).all()
    recs = []
    for h in hotels:
        kpi = compute_hotel_kpis(db, h)
        base_rate = kpi["adr"] or 180.0
        quote = calculate_dynamic_quote(base_rate, kpi["occupancy_rate"], days_to_checkin=10)
        recs.append({
            "hotel_id": h.id,
            "hotel_name": h.name,
            "current_occupancy_pct": kpi["occupancy_rate"],
            "current_adr": round(base_rate, 2),
            "recommended_rate": quote["recommended_nightly_rate"],
            "delta_percent": quote["delta_percent"],
            "approval_status": "pending_review",
            "auto_applied": False,
        })
    return {"note": "Advisory only — commercial price changes require authorized human approval.", "items": recs}


@router.get("/churn-and-clv")
def churn_and_clv(
    user: User = Depends(require_roles("org_admin", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    now = datetime.now(timezone.utc)
    rows = db.query(Customer).filter(Customer.organization_id == org_id, Customer.is_deleted.is_(False)).all()
    payload = []
    for c in rows:
        last_dt = c.last_booking_at
        if last_dt is not None and last_dt.tzinfo is None:
            last_dt = last_dt.replace(tzinfo=timezone.utc)
        days_since = (now - last_dt).days if last_dt else 150
        payload.append({
            "id": c.id,
            "full_name": c.full_name,
            "total_bookings": c.total_bookings,
            "total_spend": c.total_spend,
            "cancellation_count": c.cancellation_count,
            "satisfaction_score": c.satisfaction_score,
            "days_since_last_booking": days_since,
        })
    items = predict_customer_churn_and_clv(payload)
    high_risk = sum(1 for i in items if i["risk_tier"] == "high")
    return {"total_customers": len(items), "high_risk_count": high_risk, "customers": items}


@router.get("/fraud-alerts")
def fraud_alerts(
    user: User = Depends(require_roles("org_admin", "finance_manager", "agency_admin")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    rows = db.query(Booking).filter(Booking.organization_id == org_id, Booking.is_deleted.is_(False)).all()
    data = [
        {
            "id": b.id,
            "reference_code": b.reference_code,
            "total_amount": b.total_amount,
            "discount_amount": b.discount_amount,
            "refunded_amount": b.refunded_amount,
            "cancellation_fee": b.cancellation_fee,
        }
        for b in rows
    ]
    alerts = detect_booking_fraud_anomalies(data)
    return {"scanned_bookings": len(data), "alerts_count": len(alerts), "alerts": alerts}


@router.get("/sentiment")
def sentiment_overview(
    user: User = Depends(require_roles("org_admin", "agency_admin", "hotel_manager", "tour_operator")),
    db: Session = Depends(get_db),
):
    _ = user
    reviews = []
    for r in db.query(HotelReview).all():
        reviews.append({"source": "hotel", "rating": r.rating, "comment": r.comment})
    for r in db.query(DestinationReview).all():
        reviews.append({"source": "destination", "rating": r.rating, "comment": r.comment})
    for r in db.query(TourReview).all():
        reviews.append({"source": "tour", "rating": r.rating, "comment": r.comment})
    return analyze_reviews_sentiment(reviews)


@router.get("/destination-intelligence")
def destination_intelligence(_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dests = db.query(Destination).filter(Destination.is_deleted.is_(False)).all()
    items = []
    for d in dests:
        growth_index = round((d.popularity_score * 0.6 + d.rating * 12.0), 1)
        tier = "Hotspot" if growth_index >= 95 else ("Growing" if growth_index >= 80 else "Emerging")
        items.append({
            "id": d.id,
            "name": d.name,
            "country": d.country_name,
            "category": d.category,
            "best_season": d.best_season,
            "popularity_score": d.popularity_score,
            "rating": d.rating,
            "daily_budget": d.average_daily_budget,
            "growth_index": growth_index,
            "demand_tier": tier,
            "is_sandbox": d.is_sandbox,
        })
    items.sort(key=lambda x: x["growth_index"], reverse=True)
    return items
