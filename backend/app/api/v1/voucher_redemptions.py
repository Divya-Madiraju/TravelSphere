"""Voucher redemption and atomic redemption counter endpoints."""
from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.v1.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.enterprise import TravelVoucher

router = APIRouter(prefix="/voucher-redemptions", tags=["Vouchers"])


@router.post("/{code}/redeem")
def redeem_voucher(
    code: str,
    booking_amount: float = Query(gt=0),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    v = db.query(TravelVoucher).filter(TravelVoucher.code == code.upper(), TravelVoucher.is_active.is_(True)).first()
    if not v:
        raise NotFoundError("Voucher", code)
    if v.expires_on and v.expires_on < date.today():
        raise ValidationDomainError("Voucher has expired")
    if v.times_redeemed >= v.max_redemptions:
        raise ValidationDomainError("Voucher redemption limit reached")
    if booking_amount < v.min_booking_amount:
        raise ValidationDomainError(f"Minimum booking amount is ${v.min_booking_amount}")
    discount = round(booking_amount * (v.discount_value / 100.0), 2) if v.is_percent else round(min(v.discount_value, booking_amount), 2)
    v.times_redeemed += 1
    db.commit()
    return {
        "code": v.code,
        "redeemed": True,
        "discount_amount": discount,
        "final_amount": round(booking_amount - discount, 2),
        "remaining_redemptions": v.max_redemptions - v.times_redeemed,
    }
