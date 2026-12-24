"""Unified cross-entity review moderation queue."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.v1.deps import require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.destination import DestinationReview
from app.models.hotel import HotelReview
from app.models.tour import TourReview

router = APIRouter(prefix="/moderation", tags=["Review Moderation"])

_MODELS = {
    "hotel": HotelReview,
    "destination": DestinationReview,
    "tour": TourReview,
}


@router.get("/reviews")
def list_all_reviews(
    status: str | None = None,
    _user: User = Depends(require_roles("org_admin", "agency_admin", "hotel_manager", "tour_operator")),
    db: Session = Depends(get_db),
):
    results = []
    for entity, model in _MODELS.items():
        q = db.query(model)
        if status:
            q = q.filter(model.moderation_status == status)
        for r in q.order_by(model.created_at.desc()).limit(100).all():
            results.append({
                "entity": entity,
                "id": r.id,
                "rating": r.rating,
                "comment": r.comment,
                "moderation_status": r.moderation_status,
                "created_at": str(r.created_at),
            })
    return results


@router.patch("/reviews/{entity}/{review_id}")
def moderate_review(
    entity: str,
    review_id: str,
    new_status: str = Query(pattern="^(approved|pending|rejected|flagged)$"),
    _user: User = Depends(require_roles("org_admin", "agency_admin")),
    db: Session = Depends(get_db),
):
    model = _MODELS.get(entity)
    if not model:
        raise NotFoundError("ReviewEntity", entity)
    rev = db.query(model).filter(model.id == review_id).first()
    if not rev:
        raise NotFoundError("Review", review_id)
    rev.moderation_status = new_status
    db.commit()
    return {"entity": entity, "id": rev.id, "moderation_status": rev.moderation_status}
