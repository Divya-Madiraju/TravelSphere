"""Finance workflow actions: mark commissions paid, approve expenses, list/settle supplier payouts."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, require_org_access, require_roles
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.finance import Commission, Expense, SupplierSettlement

router = APIRouter(prefix="/finance-ops", tags=["Finance Workflows"])


@router.patch("/commissions/{commission_id}/mark-paid")
def mark_commission_paid(commission_id: str, user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    c = db.query(Commission).filter(Commission.id == commission_id).first()
    if not c:
        raise NotFoundError("Commission", commission_id)
    check_resource_org(user, c.organization_id)
    c.is_paid = True
    db.commit()
    return {"id": c.id, "is_paid": True, "amount": c.amount}


@router.patch("/expenses/{expense_id}/status")
def update_expense_status(
    expense_id: str,
    new_status: str = Query(pattern="^(approved|rejected|paid)$"),
    user: User = Depends(require_roles("org_admin", "finance_manager")),
    db: Session = Depends(get_db),
):
    e = db.query(Expense).filter(Expense.id == expense_id).first()
    if not e:
        raise NotFoundError("Expense", expense_id)
    check_resource_org(user, e.organization_id)
    e.status = new_status
    db.commit()
    return {"id": e.id, "status": e.status}


@router.get("/settlements")
def list_settlements(user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    org_id = require_org_access(user, None)
    rows = db.query(SupplierSettlement).filter(SupplierSettlement.organization_id == org_id).order_by(SupplierSettlement.settlement_date.desc()).all()
    return [{"id": r.id, "supplier_id": r.supplier_id, "reference": r.reference, "amount": r.amount, "settlement_date": str(r.settlement_date), "status": r.status} for r in rows]


@router.patch("/settlements/{settlement_id}/mark-settled")
def mark_settled(settlement_id: str, user: User = Depends(require_roles("org_admin", "finance_manager")), db: Session = Depends(get_db)):
    r = db.query(SupplierSettlement).filter(SupplierSettlement.id == settlement_id).first()
    if not r:
        raise NotFoundError("SupplierSettlement", settlement_id)
    check_resource_org(user, r.organization_id)
    r.status = "settled"
    db.commit()
    return {"id": r.id, "status": r.status}
