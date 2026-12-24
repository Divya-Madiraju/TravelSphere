"""Extended domain BI analytics: branch revenue, market research, tour capacity, flight load factor, transport maintenance."""
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.v1.deps import require_org_access, require_roles
from app.core.database import get_db
from app.models.auth import User
from app.models.booking import Booking
from app.models.crm import LoyaltyAccount
from app.models.destination import Destination
from app.models.document import TravelDocument
from app.models.employee import AttendanceRecord, Employee, LeaveRequest
from app.models.enterprise import CorporateAccount
from app.models.organization import Agency, Branch
from app.models.tour import TourPackage, TourSchedule
from app.models.transport import Flight, VehicleMaintenanceRecord
from datetime import date, timedelta

router = APIRouter(prefix="/bi-extended", tags=["Extended BI Analytics"])


@router.get("/branches")
def branch_revenue_rollup(user: User = Depends(require_roles("org_admin", "agency_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    branches = {b.id: b for b in db.query(Branch).filter(Branch.organization_id == org_id).all()}
    totals: dict[str, dict] = {bid: {"branch_id": bid, "branch_name": b.name, "city": b.city, "bookings": 0, "revenue": 0.0} for bid, b in branches.items()}
    for bk in db.query(Booking).filter(Booking.organization_id == org_id, Booking.status.not_in(["cancelled", "failed"])).all():
        if bk.branch_id in totals:
            totals[bk.branch_id]["bookings"] += 1
            totals[bk.branch_id]["revenue"] = round(totals[bk.branch_id]["revenue"] + bk.total_amount, 2)
    return list(totals.values())


@router.get("/market-research")
def destination_seasonality_matrix(_user: User = Depends(require_roles("org_admin", "agency_admin", "tour_operator")), db: Session = Depends(get_db)):
    dests = db.query(Destination).filter(Destination.is_deleted.is_(False)).all()
    by_season: dict[str, list[dict]] = defaultdict(list)
    for d in dests:
        by_season[d.best_season].append({"name": d.name, "category": d.category, "popularity_score": d.popularity_score, "daily_budget": d.average_daily_budget})
    return {
        "total_destinations": len(dests),
        "seasonality_matrix": {
            s: {"count": len(items), "avg_popularity": round(sum(i["popularity_score"] for i in items) / len(items), 1), "avg_daily_budget": round(sum(i["daily_budget"] for i in items) / len(items), 2)}
            for s, items in by_season.items()
        },
    }


@router.get("/tour-capacity")
def tour_capacity_forecast(user: User = Depends(require_roles("org_admin", "tour_operator", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    pkgs = {p.id: p for p in db.query(TourPackage).filter(TourPackage.organization_id == org_id).all()}
    scheds = db.query(TourSchedule).filter(TourSchedule.package_id.in_(pkgs.keys())).all() if pkgs else []
    rows = []
    for s in scheds:
        util = round((s.booked_count / s.capacity) * 100.0, 1) if s.capacity else 0.0
        rows.append({"schedule_id": s.id, "package_title": pkgs[s.package_id].title, "start_date": str(s.start_date), "booked": s.booked_count, "capacity": s.capacity, "utilization_pct": util, "alert": "near_sellout" if util >= 85 else "normal"})
    return rows


@router.get("/flight-load-factor")
def flight_load_factor(user: User = Depends(require_roles("org_admin", "transport_manager", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    flights = db.query(Flight).filter(Flight.organization_id == org_id, Flight.is_deleted.is_(False)).all()
    total_cap = sum(f.seats_total for f in flights)
    total_sold = sum(max(0, f.seats_total - f.seats_available) for f in flights)
    return {"flights_count": len(flights), "total_seats": total_cap, "seats_sold": total_sold, "avg_load_factor_pct": round((total_sold / total_cap) * 100.0, 2) if total_cap else 0.0}


@router.get("/transport-maintenance-cost")
def transport_maintenance_cost(_user: User = Depends(require_roles("org_admin", "transport_manager", "finance_manager")), db: Session = Depends(get_db)):
    recs = db.query(VehicleMaintenanceRecord).all()
    return {"records_count": len(recs), "total_cost": round(sum(r.cost for r in recs), 2)}


@router.get("/corporate-summary")
def corporate_spend_summary(user: User = Depends(require_roles("org_admin", "corporate_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    accts = db.query(CorporateAccount).filter(CorporateAccount.organization_id == org_id, CorporateAccount.is_deleted.is_(False)).all()
    budget = sum(a.annual_budget for a in accts)
    spent = sum(a.spent_amount for a in accts)
    return {"accounts_count": len(accts), "total_budget": round(budget, 2), "total_spent": round(spent, 2), "utilization_pct": round((spent / budget) * 100.0, 2) if budget else 0.0}


@router.get("/loyalty-summary")
def loyalty_tier_summary(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    accts = db.query(LoyaltyAccount).filter(LoyaltyAccount.organization_id == org_id).all()
    tiers: dict[str, int] = defaultdict(int)
    for a in accts:
        tiers[a.tier] += 1
    return {"total_members": len(accts), "total_points_balance": sum(a.points_balance for a in accts), "by_tier": dict(tiers)}


@router.get("/hr-summary")
def hr_attendance_summary(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    emps = db.query(Employee).filter(Employee.organization_id == org_id, Employee.is_deleted.is_(False)).count()
    pending_leaves = db.query(LeaveRequest).filter(LeaveRequest.organization_id == org_id, LeaveRequest.status == "pending").count()
    attendance = db.query(AttendanceRecord).filter(AttendanceRecord.organization_id == org_id).count()
    return {"active_employees": emps, "pending_leaves": pending_leaves, "attendance_records": attendance}


@router.get("/document-compliance-summary")
def document_compliance_summary(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    docs = db.query(TravelDocument).filter(TravelDocument.organization_id == org_id, TravelDocument.is_deleted.is_(False)).all()
    cutoff = date.today() + timedelta(days=180)
    return {
        "total_documents": len(docs),
        "expired": sum(1 for d in docs if d.expiry_date and d.expiry_date < date.today()),
        "expiring_within_180d": sum(1 for d in docs if d.expiry_date and date.today() <= d.expiry_date <= cutoff),
        "valid_long_term": sum(1 for d in docs if not d.expiry_date or d.expiry_date > cutoff),
    }


@router.get("/organization-overview")
def organization_footprint(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    return {
        "organization_id": org_id,
        "agencies_count": db.query(Agency).filter(Agency.organization_id == org_id, Agency.is_deleted.is_(False)).count(),
        "branches_count": db.query(Branch).filter(Branch.organization_id == org_id, Branch.is_deleted.is_(False)).count(),
    }
