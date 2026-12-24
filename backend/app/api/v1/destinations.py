from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user, get_optional_user, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError
from app.models.auth import User
from app.models.destination import Attraction, Country, Destination, DestinationReview
from app.schemas.destination import (
    AttractionCreate,
    AttractionResponse,
    CountryCreate,
    CountryResponse,
    DestinationCreate,
    DestinationResponse,
    DestinationReviewCreate,
    DestinationReviewResponse,
)

router = APIRouter(prefix="/destinations", tags=["Destinations"])


@router.get("/countries", response_model=list[CountryResponse])
def list_countries(db: Session = Depends(get_db)):
    return db.query(Country).order_by(Country.name.asc()).all()


@router.post("/countries", response_model=CountryResponse, status_code=status.HTTP_201_CREATED)
def create_country(
    payload: CountryCreate,
    _user: User = Depends(require_roles("org_admin", "tour_operator")),
    db: Session = Depends(get_db),
):
    if db.query(Country).filter(or_(Country.name == payload.name, Country.iso_code == payload.iso_code.upper())).first():
        raise ConflictError("Country already exists")
    country = Country(**{**payload.model_dump(), "iso_code": payload.iso_code.upper()})
    db.add(country)
    db.commit()
    db.refresh(country)
    return country


@router.get("", response_model=list[DestinationResponse])
def list_destinations(
    q: Optional[str] = None,
    category: Optional[str] = None,
    season: Optional[str] = None,
    featured: Optional[bool] = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Destination).filter(Destination.is_deleted.is_(False))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(or_(Destination.name.ilike(like), Destination.city_name.ilike(like), Destination.country_name.ilike(like)))
    if category:
        query = query.filter(Destination.category == category)
    if season:
        query = query.filter(Destination.best_season == season)
    if featured is not None:
        query = query.filter(Destination.is_featured == featured)
    return query.order_by(Destination.popularity_score.desc()).limit(limit).all()


@router.post("", response_model=DestinationResponse, status_code=status.HTTP_201_CREATED)
def create_destination(
    payload: DestinationCreate,
    _user: User = Depends(require_roles("org_admin", "agency_admin", "tour_operator")),
    db: Session = Depends(get_db),
):
    dest = Destination(**payload.model_dump())
    db.add(dest)
    db.commit()
    db.refresh(dest)
    return dest


@router.get("/{destination_id}", response_model=DestinationResponse)
def get_destination(destination_id: str, db: Session = Depends(get_db)):
    dest = db.query(Destination).filter(Destination.id == destination_id, Destination.is_deleted.is_(False)).first()
    if not dest:
        raise NotFoundError("Destination", destination_id)
    return dest


@router.get("/{destination_id}/attractions", response_model=list[AttractionResponse])
def list_attractions(destination_id: str, db: Session = Depends(get_db)):
    return db.query(Attraction).filter(Attraction.destination_id == destination_id).order_by(Attraction.rating.desc()).all()


@router.post("/{destination_id}/attractions", response_model=AttractionResponse, status_code=status.HTTP_201_CREATED)
def add_attraction(
    destination_id: str,
    payload: AttractionCreate,
    _user: User = Depends(require_roles("org_admin", "tour_operator")),
    db: Session = Depends(get_db),
):
    dest = db.query(Destination).filter(Destination.id == destination_id, Destination.is_deleted.is_(False)).first()
    if not dest:
        raise NotFoundError("Destination", destination_id)
    attr = Attraction(destination_id=destination_id, **payload.model_dump())
    db.add(attr)
    db.commit()
    db.refresh(attr)
    return attr


@router.get("/{destination_id}/reviews", response_model=list[DestinationReviewResponse])
def list_reviews(destination_id: str, db: Session = Depends(get_db)):
    return (
        db.query(DestinationReview)
        .filter(DestinationReview.destination_id == destination_id, DestinationReview.moderation_status == "approved")
        .order_by(DestinationReview.created_at.desc())
        .all()
    )


@router.post("/{destination_id}/reviews", response_model=DestinationReviewResponse, status_code=status.HTTP_201_CREATED)
def add_review(
    destination_id: str,
    payload: DestinationReviewCreate,
    user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    dest = db.query(Destination).filter(Destination.id == destination_id, Destination.is_deleted.is_(False)).first()
    if not dest:
        raise NotFoundError("Destination", destination_id)
    review = DestinationReview(
        destination_id=destination_id,
        user_id=user.id if user else None,
        **payload.model_dump(),
    )
    db.add(review)
    db.flush()
    avg_rating = db.query(func.avg(DestinationReview.rating)).filter(DestinationReview.destination_id == destination_id).scalar()
    if avg_rating is not None:
        dest.rating = round(float(avg_rating), 2)
    db.commit()
    db.refresh(review)
    return review
