"""CRM RFM/CLV CSV export & Itinerary category budget breakdown."""
import csv
from collections import defaultdict
from datetime import datetime, timezone
from io import StringIO
from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenError, NotFoundError
from app.models.auth import User
from app.models.crm import Customer
from app.models.itinerary import Itinerary
from app.services.ml_engine import predict_customer_churn_and_clv

router = APIRouter(prefix="/exports-extra", tags=["Extended Exports"])


@router.get("/crm-rfm.csv")
def export_crm_rfm(user: User = Depends(require_roles("org_admin", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    now = datetime.now(timezone.utc)
    rows = db.query(Customer).filter(Customer.organization_id == org_id, Customer.is_deleted.is_(False)).all()
    payload = []
    for c in rows:
        ld = c.last_booking_at
        if ld and ld.tzinfo is None:
            ld = ld.replace(tzinfo=timezone.utc)
        payload.append({
            "id": c.id, "full_name": c.full_name, "total_bookings": c.total_bookings,
            "total_spend": c.total_spend, "cancellation_count": c.cancellation_count,
            "satisfaction_score": c.satisfaction_score, "days_since_last_booking": (now - ld).days if ld else 150,
        })
    scored = predict_customer_churn_and_clv(payload)
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(["Customer", "RFM Segment", "Churn Probability", "Risk Tier", "Predicted CLV", "Recommended Action"])
    for s in scored:
        w.writerow([s["full_name"], s["rfm_segment"], s["churn_probability"], s["risk_tier"], s["predicted_clv"], s["recommended_action"]])
    return Response(content=buf.getvalue().encode("utf-8"), media_type="text/csv", headers={"Content-Disposition": 'attachment; filename="crm-rfm-clv.csv"'})


@router.get("/itineraries/{itinerary_id}/budget-breakdown")
def itinerary_budget_breakdown(itinerary_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    itin = db.query(Itinerary).filter(Itinerary.id == itinerary_id, Itinerary.is_deleted.is_(False)).first()
    if not itin:
        raise NotFoundError("Itinerary", itinerary_id)
    if itin.user_id != user.id and "super_admin" not in user.role_names and itin.organization_id != user.organization_id:
        raise ForbiddenError("Access denied")
    by_cat: dict[str, float] = defaultdict(float)
    for d in itin.days:
        for i in d.items:
            by_cat[i.category] += float(i.estimated_cost)
    return {
        "itinerary_id": itin.id,
        "budget_limit": itin.budget_limit,
        "estimated_cost": itin.estimated_cost,
        "remaining": round(itin.budget_limit - itin.estimated_cost, 2),
        "by_category": {k: round(v, 2) for k, v in by_cat.items()},
    }
