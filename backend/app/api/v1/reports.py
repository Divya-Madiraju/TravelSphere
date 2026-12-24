import csv
from io import BytesIO, StringIO
from fastapi import APIRouter, Depends, Query, Response
from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session
from app.api.v1.deps import require_org_access, require_roles
from app.core.database import get_db
from app.models.auth import User
from app.models.booking import Booking
from app.models.finance import Expense, Payment

router = APIRouter(prefix="/reports", tags=["Reporting & Exports"])


def _collect_bookings_rows(db: Session, org_id: str) -> tuple[list[str], list[list]]:
    headers = ["Reference", "Type", "Status", "Subtotal", "Tax", "Total", "Paid", "Start Date", "Sandbox"]
    bookings = db.query(Booking).filter(Booking.organization_id == org_id, Booking.is_deleted.is_(False)).order_by(Booking.created_at.desc()).limit(500).all()
    rows = [
        [b.reference_code, b.booking_type, b.status, b.subtotal, b.tax_amount, b.total_amount, b.paid_amount, str(b.travel_start_date or ""), "Yes" if b.is_sandbox else "No"]
        for b in bookings
    ]
    return headers, rows


def _collect_finance_rows(db: Session, org_id: str) -> tuple[list[str], list[list]]:
    headers = ["Type", "Reference/Vendor", "Category", "Amount", "Date", "Status"]
    rows: list[list] = []
    for p in db.query(Payment).filter(Payment.organization_id == org_id).order_by(Payment.created_at.desc()).limit(250).all():
        rows.append(["Payment", p.transaction_ref, p.payment_type, p.amount, str(p.paid_at.date() if p.paid_at else ""), p.status])
    for e in db.query(Expense).filter(Expense.organization_id == org_id).order_by(Expense.expense_date.desc()).limit(250).all():
        rows.append(["Expense", e.vendor, e.category, -e.amount, str(e.expense_date), e.status])
    return headers, rows


def _to_csv(headers: list[str], rows: list[list]) -> bytes:
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def _to_excel(title: str, headers: list[str], rows: list[list]) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title[:31]
    ws.append(headers)
    for r in rows:
        ws.append(r)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _to_pdf(title: str, headers: list[str], rows: list[list]) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    story = [Paragraph(f"TravelSphere — {title}", styles["Title"]), Spacer(1, 12)]
    data = [headers] + [[str(c) for c in r] for r in rows[:100]]
    tbl = Table(data, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F2942")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
    ]))
    story.append(tbl)
    doc.build(story)
    return buf.getvalue()


@router.get("/export")
def export_report(
    report_type: str = Query(default="bookings", pattern="^(bookings|finance)$"),
    fmt: str = Query(default="csv", pattern="^(csv|xlsx|pdf)$"),
    user: User = Depends(require_roles("org_admin", "agency_admin", "finance_manager")),
    db: Session = Depends(get_db),
):
    org_id = require_org_access(user, None)
    if report_type == "bookings":
        title = "Bookings Report"
        headers, rows = _collect_bookings_rows(db, org_id)
    else:
        title = "Financial Report"
        headers, rows = _collect_finance_rows(db, org_id)

    if fmt == "csv":
        return Response(
            content=_to_csv(headers, rows),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="travelsphere-{report_type}.csv"'},
        )
    if fmt == "xlsx":
        return Response(
            content=_to_excel(title, headers, rows),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="travelsphere-{report_type}.xlsx"'},
        )
    return Response(
        content=_to_pdf(title, headers, rows),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="travelsphere-{report_type}.pdf"'},
    )
