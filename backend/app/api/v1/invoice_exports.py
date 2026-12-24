"""ReportLab commercial PDF invoice exporter."""
from io import BytesIO
from fastapi import APIRouter, Depends, Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session
from app.api.v1.deps import check_resource_org, get_current_user
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.auth import User
from app.models.booking import Booking
from app.models.finance import Invoice

router = APIRouter(prefix="/invoice-exports", tags=["Finance Exports"])


def render_invoice_pdf(invoice: Invoice, booking: Booking | None) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=invoice.invoice_number)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"TravelSphere Invoice — {invoice.invoice_number}", styles["Title"]),
        Spacer(1, 8),
        Paragraph(f"Issue Date: {invoice.issue_date} | Due Date: {invoice.due_date} | Status: {invoice.status.upper()}", styles["Normal"]),
    ]
    if booking:
        story.append(Paragraph(f"Booking Reference: {booking.reference_code} | Currency: {booking.currency}", styles["Normal"]))
    story.append(Spacer(1, 14))
    rows = [["Line Item", "Amount"]]
    if booking:
        for item in booking.items:
            rows.append([f"{item.quantity}x {item.title} ({item.service_type})", f"${item.total_price:,.2f}"])
    rows.extend([
        ["Subtotal", f"${invoice.subtotal:,.2f}"],
        ["Discount", f"-${invoice.discount_amount:,.2f}"],
        ["Tax", f"${invoice.tax_amount:,.2f}"],
        ["Total Due", f"${invoice.total_amount:,.2f}"],
    ])
    tbl = Table(rows, colWidths=[340, 140])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F2942")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(tbl)
    doc.build(story)
    return buf.getvalue()


@router.get("/{invoice_id}/pdf")
def download_invoice_pdf(invoice_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    inv = db.query(Invoice).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise NotFoundError("Invoice", invoice_id)
    booking = db.query(Booking).filter(Booking.id == inv.booking_id).first()
    if not (booking and booking.user_id == user.id) and "super_admin" not in user.role_names:
        check_resource_org(user, inv.organization_id)
    return Response(
        content=render_invoice_pdf(inv, booking),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"'},
    )
