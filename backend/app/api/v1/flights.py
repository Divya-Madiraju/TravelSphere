from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.api.v1.deps import require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.transport import Airline, Flight
from app.schemas.transport import AirlineCreate, AirlineResponse, FlightCreate, FlightResponse

router = APIRouter(prefix="/flights", tags=["Flights & Airlines"])


@router.get("/airlines", response_model=list[AirlineResponse])
def list_airlines(db: Session = Depends(get_db)):
    return db.query(Airline).order_by(Airline.name.asc()).all()


@router.post("/airlines", response_model=AirlineResponse, status_code=status.HTTP_201_CREATED)
def create_airline(
    payload: AirlineCreate,
    _user: User = Depends(require_roles("org_admin", "transport_manager")),
    db: Session = Depends(get_db),
):
    code = payload.iata_code.upper()
    if db.query(Airline).filter(or_(Airline.iata_code == code, Airline.name == payload.name)).first():
        raise ConflictError("Airline already exists")
    airline = Airline(**{**payload.model_dump(), "iata_code": code})
    db.add(airline)
    db.commit()
    db.refresh(airline)
    return airline


@router.get("", response_model=list[FlightResponse])
def search_flights(
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    cabin_class: Optional[str] = None,
    sort_by: str = Query(default="fare_price", pattern="^(fare_price|departure_at|duration_minutes)$"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(Flight).filter(Flight.is_deleted.is_(False))
    if origin:
        like = f"%{origin.strip()}%"
        q = q.filter(or_(Flight.origin_code.ilike(like), Flight.origin_city.ilike(like)))
    if destination:
        like = f"%{destination.strip()}%"
        q = q.filter(or_(Flight.destination_code.ilike(like), Flight.destination_city.ilike(like)))
    if cabin_class:
        q = q.filter(Flight.cabin_class == cabin_class)
    order_col = getattr(Flight, sort_by)
    return q.order_by(order_col.asc()).limit(limit).all()


@router.post("", response_model=FlightResponse, status_code=status.HTTP_201_CREATED)
def create_flight(
    payload: FlightCreate,
    user: User = Depends(require_roles("org_admin", "transport_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    if payload.arrival_at <= payload.departure_at:
        raise ValidationDomainError("arrival_at must be after departure_at")
    if not db.query(Airline).filter(Airline.id == payload.airline_id).first():
        raise NotFoundError("Airline", payload.airline_id)
    flight = Flight(
        organization_id=org_id,
        seats_available=payload.seats_total,
        **{
            **payload.model_dump(),
            "origin_code": payload.origin_code.upper(),
            "destination_code": payload.destination_code.upper(),
        },
    )
    db.add(flight)
    db.commit()
    db.refresh(flight)
    return flight


@router.get("/compare-fares")
def compare_fares(
    origin_code: str,
    destination_code: str,
    db: Session = Depends(get_db),
):
    flights = (
        db.query(Flight)
        .filter(
            Flight.origin_code == origin_code.upper(),
            Flight.destination_code == destination_code.upper(),
            Flight.is_deleted.is_(False),
            Flight.seats_available > 0,
        )
        .order_by(Flight.fare_price.asc())
        .all()
    )
    if not flights:
        return {"route": f"{origin_code.upper()}-{destination_code.upper()}", "options": [], "cheapest_fare": None}
    return {
        "route": f"{origin_code.upper()}-{destination_code.upper()}",
        "cheapest_fare": flights[0].fare_price,
        "average_fare": round(sum(f.fare_price for f in flights) / len(flights), 2),
        "options": [
            {
                "flight_id": f.id,
                "flight_number": f.flight_number,
                "cabin_class": f.cabin_class,
                "fare_price": f.fare_price,
                "duration_minutes": f.duration_minutes,
                "seats_available": f.seats_available,
                "is_sandbox": f.is_sandbox,
            }
            for f in flights
        ],
    }


@router.patch("/{flight_id}/cancel", response_model=FlightResponse)
def cancel_flight(
    flight_id: str,
    user: User = Depends(require_roles("org_admin", "transport_manager")),
    db: Session = Depends(get_db),
):
    flight = db.query(Flight).filter(Flight.id == flight_id, Flight.is_deleted.is_(False)).first()
    if not flight:
        raise NotFoundError("Flight", flight_id)
    require_org_access(user, flight.organization_id)
    flight.status = "cancelled"
    db.commit()
    db.refresh(flight)
    return flight
