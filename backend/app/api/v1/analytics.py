from collections import defaultdict
from fastapi import APIRouter, Depends, Response
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.api.v1.deps import require_org_access, require_roles
from app.core.database import get_db
from app.core.redis_client import cache_client
from app.models.auth import User
from app.models.booking import Booking
from app.models.crm import Customer
from app.models.destination import Destination
from app.models.employee import Employee
from app.models.finance import Commission, Expense, Payment, Refund
from app.models.hotel import Hotel
from app.models.supplier import Supplier
from app.models.tour import TourPackage
from app.services.hotel_analytics_service import compute_hotel_kpis

router = APIRouter(prefix="/analytics", tags=["Business Intelligence & Analytics"])


@router.get("/executive")
def executive_dashboard(
    user: User = Depends(require_roles("org_admin", "agency_admin", "finance_manager", "hotel_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    cache_key = f"bi:exec:{org_id}"
    cached = cache_client.get_json(cache_key)
    if cached:
        return cached

    bookings = db.query(Booking).filter(Booking.organization_id == org_id, Booking.is_deleted.is_(False)).all()
    by_status: dict[str, int] = defaultdict(int)
    monthly_rev: dict[str, float] = defaultdict(float)
    monthly_cnt: dict[str, int] = defaultdict(int)
    for b in bookings:
        by_status[b.status] += 1
        ym = b.created_at.strftime("%Y-%m") if b.created_at else "unknown"
        monthly_cnt[ym] += 1
        if b.status not in {"cancelled", "failed", "refunded"}:
            monthly_rev[ym] += float(b.total_amount)

    gross_rev = float(db.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(Payment.organization_id == org_id, Payment.status == "succeeded").scalar())
    total_refunds = float(db.query(func.coalesce(func.sum(Refund.amount), 0.0)).filter(Refund.organization_id == org_id).scalar())
    total_customers = db.query(Customer).filter(Customer.organization_id == org_id, Customer.is_deleted.is_(False)).count()
    active_partners = db.query(Supplier).filter(Supplier.organization_id == org_id, Supplier.is_deleted.is_(False), Supplier.is_active.is_(True)).count()
    repeat_customers = db.query(Customer).filter(Customer.organization_id == org_id, Customer.total_bookings >= 2).count()

    hotels = db.query(Hotel).filter(Hotel.organization_id == org_id, Hotel.is_deleted.is_(False)).all()
    hotel_kpis = [compute_hotel_kpis(db, h) for h in hotels]
    avg_occ = round(sum(h["occupancy_rate"] for h in hotel_kpis) / len(hotel_kpis), 2) if hotel_kpis else 0.0

    total_b = len(bookings)
    confirmed_b = by_status["confirmed"] + by_status["completed"]
    conv_rate = round((confirmed_b / total_b) * 100.0, 2) if total_b else 0.0
    abv = round(sum(b.total_amount for b in bookings) / total_b, 2) if total_b else 0.0
    retention_rate = round((repeat_customers / total_customers) * 100.0, 2) if total_customers else 0.0

    trend = [{"month": m, "bookings": monthly_cnt[m], "revenue": round(monthly_rev[m], 2)} for m in sorted(monthly_cnt.keys())]
    top_dests = [
        {"name": d.name, "country": d.country_name, "popularity_score": d.popularity_score, "rating": d.rating}
        for d in db.query(Destination).filter(Destination.is_deleted.is_(False)).order_by(Destination.popularity_score.desc()).limit(6).all()
    ]

    result = {
        "kpis": {
            "total_bookings": total_b,
            "confirmed_bookings": confirmed_b,
            "pending_bookings": by_status["pending"] + by_status["payment_pending"],
            "cancelled_bookings": by_status["cancelled"],
            "total_revenue": round(gross_rev, 2),
            "net_revenue": round(gross_rev - total_refunds, 2),
            "total_customers": total_customers,
            "active_partners": active_partners,
            "hotel_occupancy_pct": avg_occ,
            "average_booking_value": abv,
            "booking_conversion_rate": conv_rate,
            "customer_retention_rate": retention_rate,
        },
        "bookings_by_status": dict(by_status),
        "monthly_trend": trend,
        "top_destinations": top_dests,
    }
    cache_client.set_json(cache_key, result, ttl_seconds=30)
    return result


@router.get("/agents")
def agent_analytics(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    emps = db.query(Employee).filter(Employee.organization_id == org_id, Employee.is_deleted.is_(False)).order_by(Employee.sales_total.desc()).all()
    comms = db.query(Commission).filter(Commission.organization_id == org_id).all()
    comm_by_name: dict[str, float] = defaultdict(float)
    for c in comms:
        comm_by_name[c.recipient_name] += float(c.amount)
    return [
        {
            "id": e.id,
            "name": e.full_name,
            "role_title": e.role_title,
            "department": e.department,
            "sales_total": round(e.sales_total, 2),
            "commission_rate": e.commission_rate,
            "estimated_commission": round(comm_by_name.get(e.full_name, e.sales_total * e.commission_rate / 100.0), 2),
        }
        for e in emps
    ]


@router.get("/tours")
def tour_analytics(user: User = Depends(require_roles("org_admin", "tour_operator", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    pkgs = db.query(TourPackage).filter(TourPackage.organization_id == org_id, TourPackage.is_deleted.is_(False)).all()
    by_cat: dict[str, int] = defaultdict(int)
    for p in pkgs:
        by_cat[p.category] += 1
    return {
        "total_packages": len(pkgs),
        "by_category": dict(by_cat),
        "avg_price": round(sum(p.base_price for p in pkgs) / len(pkgs), 2) if pkgs else 0.0,
        "avg_rating": round(sum(p.rating for p in pkgs) / len(pkgs), 2) if pkgs else 0.0,
    }


@router.get("/financial")
def financial_analytics(user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    expenses = db.query(Expense).filter(Expense.organization_id == org_id).all()
    by_cat: dict[str, float] = defaultdict(float)
    for e in expenses:
        by_cat[e.category] += float(e.amount)
    payments = db.query(Payment).filter(Payment.organization_id == org_id, Payment.status == "succeeded").all()
    cash_in = round(sum(p.amount for p in payments), 2)
    cash_out = round(sum(e.amount for e in expenses), 2)
    return {
        "cash_inflow": cash_in,
        "cash_outflow": cash_out,
        "net_cash_flow": round(cash_in - cash_out, 2),
        "expenses_by_category": {k: round(v, 2) for k, v in by_cat.items()},
    }
