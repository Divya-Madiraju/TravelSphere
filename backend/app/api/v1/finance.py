import secrets
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user, require_org_access, require_roles
from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.exceptions import ConflictError, NotFoundError, ValidationDomainError
from app.models.auth import User
from app.models.booking import Booking
from app.models.finance import Commission, Expense, Invoice, Payment, Refund, SupplierSettlement
from app.services.adapters import payment_adapter
from app.services.booking_engine import transition_booking_status

router = APIRouter(prefix="/finance", tags=["Payments & Finance"])


class ChargeRequest(BaseModel):
    booking_id: str
    amount: float = Field(gt=0)
    payment_type: str = "full"
    payment_token: str = Field(default="tok_sandbox_ok", description="Tokenized payment instrument; raw cards prohibited.")
    notes: Optional[str] = None


class PaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    booking_id: str
    transaction_ref: str
    provider: str
    payment_type: str
    currency: str
    amount: float
    status: str
    paid_at: Optional[datetime] = None
    is_sandbox: bool


class RefundRequest(BaseModel):
    payment_id: str
    amount: float = Field(gt=0)
    reason: str = "Customer requested cancellation"


class RefundResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    booking_id: str
    payment_id: str
    refund_ref: str
    amount: float
    reason: str
    status: str
    is_sandbox: bool


class InvoiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    booking_id: str
    invoice_number: str
    issue_date: date
    due_date: date
    subtotal: float
    tax_amount: float
    discount_amount: float
    total_amount: float
    status: str


class ExpenseCreate(BaseModel):
    category: str
    vendor: str = ""
    amount: float = Field(gt=0)
    expense_date: date
    description: Optional[str] = None
    branch_id: Optional[str] = None


class ExpenseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    category: str
    vendor: str
    amount: float
    expense_date: date
    description: Optional[str] = None
    status: str


class CommissionCreate(BaseModel):
    booking_id: str
    recipient_type: str = "agent"
    recipient_name: str
    rate_percent: float = Field(ge=0, le=50)


class CommissionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    booking_id: str
    recipient_type: str
    recipient_name: str
    rate_percent: float
    amount: float
    is_paid: bool


class SettlementCreate(BaseModel):
    supplier_id: str
    amount: float = Field(gt=0)
    settlement_date: date
    notes: Optional[str] = None


class SettlementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    supplier_id: str
    reference: str
    amount: float
    settlement_date: date
    status: str


@router.post("/payments/charge", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def process_payment(payload: ChargeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    booking = db.query(Booking).filter(Booking.id == payload.booking_id, Booking.is_deleted.is_(False)).first()
    if not booking:
        raise NotFoundError("Booking", payload.booking_id)
    if booking.user_id != user.id and "super_admin" not in user.role_names:
        check_resource_org(user, booking.organization_id)
    if booking.status in {"cancelled", "refunded"}:
        raise ConflictError("Cannot accept payment for a cancelled or refunded booking")

    result = payment_adapter.charge(payload.amount, booking.currency, booking.reference_code, payload.payment_token)
    if result.get("status") != "succeeded":
        raise ValidationDomainError(result.get("reason", "Payment declined"))

    payment = Payment(
        organization_id=booking.organization_id,
        booking_id=booking.id,
        user_id=user.id,
        transaction_ref=result["transaction_ref"],
        provider=result["provider"],
        payment_type=payload.payment_type,
        currency=booking.currency,
        amount=round(payload.amount, 2),
        status="succeeded",
        paid_at=datetime.now(timezone.utc),
        notes=payload.notes,
        is_sandbox=bool(result.get("is_sandbox", True)),
    )
    db.add(payment)
    booking.paid_amount = round(booking.paid_amount + payload.amount, 2)

    if not db.query(Invoice).filter(Invoice.booking_id == booking.id).first():
        db.add(
            Invoice(
                organization_id=booking.organization_id,
                booking_id=booking.id,
                invoice_number=f"INV-{datetime.now(timezone.utc).strftime('%Y%m')}-{secrets.token_hex(3).upper()}",
                issue_date=date.today(),
                due_date=date.today() + timedelta(days=7),
                subtotal=booking.subtotal,
                tax_amount=booking.tax_amount,
                discount_amount=booking.discount_amount,
                total_amount=booking.total_amount,
                status="paid" if booking.paid_amount >= booking.total_amount else "issued",
            )
        )
    else:
        inv = db.query(Invoice).filter(Invoice.booking_id == booking.id).first()
        if inv and booking.paid_amount >= booking.total_amount:
            inv.status = "paid"

    if booking.paid_amount >= booking.total_amount and booking.status in {"pending", "payment_pending"}:
        transition_booking_status(db, booking, "confirmed", actor_user_id=user.id, reason="Confirmed upon full payment")
    else:
        db.commit()
    db.refresh(payment)
    return payment


@router.get("/payments", response_model=list[PaymentResponse])
def list_payments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Payment)
    if set(user.role_names) == {"traveller"} or not user.organization_id:
        q = q.filter(Payment.user_id == user.id)
    elif "super_admin" not in user.role_names:
        q = q.filter(Payment.organization_id == user.organization_id)
    return q.order_by(Payment.created_at.desc()).all()


@router.post("/refunds", response_model=RefundResponse, status_code=status.HTTP_201_CREATED)
def process_refund(
    payload: RefundRequest,
    user: User = Depends(require_roles("org_admin", "finance_manager", "agency_admin")),
    db: Session = Depends(get_db),
):
    payment = db.query(Payment).filter(Payment.id == payload.payment_id).first()
    if not payment:
        raise NotFoundError("Payment", payload.payment_id)
    check_resource_org(user, payment.organization_id)
    already = db.query(func.coalesce(func.sum(Refund.amount), 0.0)).filter(Refund.payment_id == payment.id).scalar()
    if already + payload.amount > payment.amount + 0.01:
        raise ValidationDomainError("Refund exceeds original payment amount")
    gw = payment_adapter.refund(payment.transaction_ref, payload.amount, payload.reason)
    refund = Refund(
        organization_id=payment.organization_id,
        booking_id=payment.booking_id,
        payment_id=payment.id,
        refund_ref=gw["refund_ref"],
        amount=round(payload.amount, 2),
        reason=payload.reason,
        status="processed",
        is_sandbox=bool(gw.get("is_sandbox", True)),
    )
    db.add(refund)
    booking = db.query(Booking).filter(Booking.id == payment.booking_id).first()
    if booking:
        booking.refunded_amount = round(booking.refunded_amount + payload.amount, 2)
        if booking.status in {"confirmed", "cancelled", "completed"} and booking.refunded_amount >= max(0.0, booking.paid_amount - booking.cancellation_fee):
            booking.status = "refunded"
    record_audit_event(
        db,
        action="payment.refunded",
        resource_type="refund",
        resource_id=refund.refund_ref,
        actor_user_id=user.id,
        organization_id=payment.organization_id,
        details={"amount": payload.amount, "reason": payload.reason},
    )
    db.commit()
    db.refresh(refund)
    return refund


@router.get("/invoices", response_model=list[InvoiceResponse])
def list_invoices(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Invoice)
    if "super_admin" not in user.role_names and user.organization_id:
        q = q.filter(Invoice.organization_id == user.organization_id)
    return q.order_by(Invoice.issue_date.desc()).all()


@router.get("/expenses", response_model=list[ExpenseResponse])
def list_expenses(user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    return db.query(Expense).filter(Expense.organization_id == org_id).order_by(Expense.expense_date.desc()).all()


@router.post("/expenses", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED)
def create_expense(payload: ExpenseCreate, user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    exp = Expense(organization_id=org_id, **payload.model_dump())
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return exp


@router.get("/commissions", response_model=list[CommissionResponse])
def list_commissions(user: User = Depends(require_roles("org_admin", "finance_manager", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    return db.query(Commission).filter(Commission.organization_id == org_id).order_by(Commission.created_at.desc()).all()


@router.post("/commissions", response_model=CommissionResponse, status_code=status.HTTP_201_CREATED)
def create_commission(payload: CommissionCreate, user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    booking = db.query(Booking).filter(Booking.id == payload.booking_id).first()
    if not booking:
        raise NotFoundError("Booking", payload.booking_id)
    check_resource_org(user, booking.organization_id)
    amt = round(booking.total_amount * (payload.rate_percent / 100.0), 2)
    comm = Commission(organization_id=org_id, booking_id=booking.id, recipient_type=payload.recipient_type, recipient_name=payload.recipient_name, rate_percent=payload.rate_percent, amount=amt)
    db.add(comm)
    db.commit()
    db.refresh(comm)
    return comm


@router.post("/settlements", response_model=SettlementResponse, status_code=status.HTTP_201_CREATED)
def create_settlement(payload: SettlementCreate, user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    st = SupplierSettlement(
        organization_id=org_id,
        reference=f"SET-{secrets.token_hex(4).upper()}",
        status="settled",
        **payload.model_dump(),
    )
    db.add(st)
    db.commit()
    db.refresh(st)
    return st


@router.get("/summary")
def financial_summary(user: User = Depends(require_roles("org_admin", "finance_manager", "agency_admin")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    gross = float(db.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter(Payment.organization_id == org_id, Payment.status == "succeeded").scalar())
    refunds = float(db.query(func.coalesce(func.sum(Refund.amount), 0.0)).filter(Refund.organization_id == org_id).scalar())
    expenses = float(db.query(func.coalesce(func.sum(Expense.amount), 0.0)).filter(Expense.organization_id == org_id).scalar())
    commissions = float(db.query(func.coalesce(func.sum(Commission.amount), 0.0)).filter(Commission.organization_id == org_id).scalar())
    settlements = float(db.query(func.coalesce(func.sum(SupplierSettlement.amount), 0.0)).filter(SupplierSettlement.organization_id == org_id).scalar())
    outstanding = float(
        db.query(func.coalesce(func.sum(Booking.total_amount - Booking.paid_amount), 0.0))
        .filter(Booking.organization_id == org_id, Booking.status.in_(["pending", "payment_pending", "confirmed"]), Booking.total_amount > Booking.paid_amount)
        .scalar()
    )
    net_revenue = gross - refunds
    net_profit = net_revenue - expenses - commissions - settlements
    return {
        "gross_revenue": round(gross, 2),
        "total_refunds": round(refunds, 2),
        "net_revenue": round(net_revenue, 2),
        "total_expenses": round(expenses, 2),
        "total_commissions": round(commissions, 2),
        "supplier_settlements": round(settlements, 2),
        "outstanding_receivables": round(outstanding, 2),
        "net_profit": round(net_profit, 2),
        "profit_margin_pct": round((net_profit / net_revenue) * 100.0, 2) if net_revenue > 0 else 0.0,
    }
