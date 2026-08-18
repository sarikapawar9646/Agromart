from flask import render_template, abort, redirect, url_for, flash, send_file
from flask_login import current_user
from ..models import Order, Invoice
from ..extentions import db
from ..utils.decorators import roles_required
from . import orders_bp
from io import BytesIO
from datetime import datetime
import decimal


GST_PERCENT = 0.05
DEFAULT_DELIVERY_CHARGES = 50.0


@orders_bp.route("/<int:order_id>")
@roles_required("trader", "admin", "farmer")
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    # Allow access to the trader who placed the order, any admin, or a farmer
    # who has one or more products in this order.
    farmer_has_item = any(item.product and getattr(item.product, 'farmer_id', None) == current_user.id for item in order.items)
    if not (order.trader_id == current_user.id or current_user.is_admin or (current_user.is_farmer and farmer_has_item)):
        abort(403)
    return render_template("orders/order_detail.html", order=order)


@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@roles_required("trader")
def cancel_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.trader_id != current_user.id:
        abort(403)

    # Only allow cancellation when the order is still Pending
    if order.status != "Pending":
        flash("This order cannot be cancelled.", "warning")
        return redirect(url_for("orders.order_detail", order_id=order.id))

    # Restore product quantities
    for item in order.items:
        item.product.quantity_available += item.quantity

    order.status = "Cancelled"
    db.session.commit()
    flash("Order cancelled.", "info")
    return redirect(url_for("trader.my_orders"))


@orders_bp.route("/<int:order_id>/confirm", methods=["POST"])
@roles_required("trader")
def confirm_order(order_id):
    order = Order.query.get_or_404(order_id)
    if order.trader_id != current_user.id:
        abort(403)

    if order.status != "Pending":
        flash("This order cannot be confirmed.", "warning")
        return redirect(url_for("orders.order_detail", order_id=order.id))

    order.status = "Confirmed"
    db.session.commit()

    # Auto-generate invoice when order is confirmed
    try:
        if not order.invoice:
            _create_invoice_for_order(order)
    except Exception as e:
        # Log but don't block the confirmation flow
        print("Invoice generation failed:", e)

    flash("Order confirmed.", "success")
    return redirect(url_for("trader.my_orders"))


def _create_invoice_for_order(order: Order, gst_pct: float = GST_PERCENT, delivery_charges: float = DEFAULT_DELIVERY_CHARGES):
    # Calculate subtotal from order items
    subtotal = sum([item.quantity * item.unit_price for item in order.items])
    gst_amount = subtotal * gst_pct
    discount = 0.0
    total = subtotal + gst_amount + delivery_charges - discount
    payment_status = "Paid" if order.payment_status == "Success" else "Unpaid"

    invoice = Invoice(
        order_id=order.id,
        subtotal=float(subtotal),
        gst_amount=float(gst_amount),
        delivery_charges=float(delivery_charges),
        discount=float(discount),
        total=float(total),
        payment_status=payment_status,
    )
    db.session.add(invoice)
    db.session.commit()

    # Now set a readable bill number
    invoice.bill_number = f"INV{invoice.created_at.strftime('%Y%m%d')}-{invoice.id:04d}"
    db.session.commit()
    return invoice


@orders_bp.route("/<int:order_id>/invoice")
@roles_required("trader", "admin", "farmer")
def view_invoice(order_id):
    order = Order.query.get_or_404(order_id)
    # Allow access to trader, admin, or farmer with products in this order
    farmer_has_item = any(item.product and getattr(item.product, 'farmer_id', None) == current_user.id for item in order.items)
    if not (order.trader_id == current_user.id or current_user.is_admin or (current_user.is_farmer and farmer_has_item)):
        abort(403)

    # Only available for confirmed orders
    if order.status != "Confirmed":
        flash("Invoice is only available for confirmed orders.", "warning")
        return redirect(url_for("orders.order_detail", order_id=order.id))

    try:
        invoice = order.invoice
    except Exception as e:
        # If invoices table doesn't exist yet (migration not run), create tables and retry.
        from sqlalchemy.exc import OperationalError
        if isinstance(e, OperationalError):
            db.create_all()
            # Re-fetch order and invoice
            order = Order.query.get_or_404(order_id)
            invoice = order.invoice
        else:
            raise

    if not invoice:
        # Create invoice on demand (should generally be created during confirmation)
        invoice = _create_invoice_for_order(order)

    return render_template("orders/invoice.html", order=order, invoice=invoice)


@orders_bp.route("/<int:order_id>/invoice/download")
@roles_required("trader", "admin", "farmer")
def download_invoice_pdf(order_id):
    order = Order.query.get_or_404(order_id)
    farmer_has_item = any(item.product and getattr(item.product, 'farmer_id', None) == current_user.id for item in order.items)
    if not (order.trader_id == current_user.id or current_user.is_admin or (current_user.is_farmer and farmer_has_item)):
        abort(403)
    invoice = order.invoice
    if not invoice:
        flash("Invoice not found.", "warning")
        return redirect(url_for("orders.view_invoice", order_id=order.id))

    # Generate PDF using reportlab
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import mm
    except Exception as e:
        # Fallback: create a minimal PDF containing invoice details if reportlab isn't available
        # This is a simple but readable fallback so downloads include invoice data even without reportlab.
        buffer = BytesIO()

        # Build a simple content stream with invoice lines
        content_lines = []
        content_lines.append("BT /F1 24 Tf 10 260 Td (AgroMart Invoice) Tj")
        content_lines.append(f"/F1 12 Tf 10 240 Td (Bill Number: {invoice.bill_number if invoice else 'UNKNOWN'}) Tj")
        content_lines.append(f"/F1 12 Tf 10 225 Td (Order ID: #{order.id}) Tj")
        content_lines.append(f"/F1 12 Tf 10 210 Td (Subtotal: ₹{invoice.subtotal:.2f}) Tj")
        content_lines.append(f"/F1 12 Tf 10 195 Td (GST: ₹{invoice.gst_amount:.2f}) Tj")
        content_lines.append(f"/F1 12 Tf 10 180 Td (Delivery Charges: ₹{invoice.delivery_charges:.2f}) Tj")
        if invoice.discount and invoice.discount > 0:
            content_lines.append(f"/F1 12 Tf 10 165 Td (Discount: -₹{invoice.discount:.2f}) Tj")
        content_lines.append(f"/F1 12 Tf 10 150 Td (Total: ₹{invoice.total:.2f}) Tj")
        content_lines.append("ET")

        content_stream = "\n".join(content_lines) + "\n"
        content_bytes = content_stream.encode("utf-8")

        # Assemble a minimalist PDF with the dynamic content length
        pdf = b"%PDF-1.4\n%Fallback PDF\n"
        pdf += b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
        pdf += b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
        pdf += b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 300] /Contents 4 0 R >>\nendobj\n"
        # Stream object with correct /Length
        pdf += b"4 0 obj\n<< /Length " + str(len(content_bytes)).encode("utf-8") + b" >>\nstream\n"
        pdf += content_bytes
        pdf += b"endstream\nendobj\n"
        pdf += b"xref\n0 5\n0000000000 65535 f \n0000000010 00000 n \n0000000060 00000 n \n0000000120 00000 n \n0000000250 00000 n \n"
        pdf += b"trailer\n<< /Root 1 0 R >>\nstartxref\n350\n%%EOF"

        buffer.write(pdf)
        buffer.seek(0)
        filename = f"invoice_{invoice.bill_number if invoice else 'UNKNOWN'}.pdf"
        return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')

    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # Header
    c.setFont("Helvetica-Bold", 16)
    c.drawString(30 * mm, (height - 30 * mm), "AgroMart Invoice")
    c.setFont("Helvetica", 10)
    c.drawString(30 * mm, (height - 36 * mm), f"Bill Number: {invoice.bill_number}")
    c.drawString(30 * mm, (height - 42 * mm), f"Bill Date: {invoice.created_at.strftime('%Y-%m-%d')}")
    c.drawString(120 * mm, (height - 36 * mm), f"Order ID: #{order.id}")
    c.drawString(120 * mm, (height - 42 * mm), f"Customer: {order.trader.name}")

    # Table header
    y = height - 58 * mm
    c.setFont("Helvetica-Bold", 9)
    c.drawString(30 * mm, y, "Product")
    c.drawString(95 * mm, y, "Qty")
    c.drawString(115 * mm, y, "Unit Price")
    c.drawString(145 * mm, y, "Subtotal")
    c.setFont("Helvetica", 9)

    y -= 6 * mm
    for item in order.items:
        c.drawString(30 * mm, y, item.product.name[:40])
        c.drawRightString(110 * mm, y, str(item.quantity))
        c.drawRightString(140 * mm, y, f"₹{item.unit_price:.2f}")
        c.drawRightString(180 * mm, y, f"₹{(item.quantity * item.unit_price):.2f}")
        y -= 6 * mm
        if y < 40 * mm:
            c.showPage()
            y = height - 30 * mm

    # Totals
    y -= 4 * mm
    c.drawRightString(160 * mm, y, "Subtotal:")
    c.drawRightString(180 * mm, y, f"₹{invoice.subtotal:.2f}")
    y -= 6 * mm
    c.drawRightString(160 * mm, y, f"GST ({int(GST_PERCENT*100)}%):")
    c.drawRightString(180 * mm, y, f"₹{invoice.gst_amount:.2f}")
    y -= 6 * mm
    c.drawRightString(160 * mm, y, "Delivery Charges:")
    c.drawRightString(180 * mm, y, f"₹{invoice.delivery_charges:.2f}")
    y -= 6 * mm
    if invoice.discount and invoice.discount > 0:
        c.drawRightString(160 * mm, y, "Discount:")
        c.drawRightString(180 * mm, y, f"-₹{invoice.discount:.2f}")
        y -= 6 * mm

    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(160 * mm, y, "Total:")
    c.drawRightString(180 * mm, y, f"₹{invoice.total:.2f}")

    y -= 12 * mm
    c.setFont("Helvetica", 9)
    c.drawString(30 * mm, y, f"Payment Status: {invoice.payment_status}")

    c.showPage()
    c.save()
    buffer.seek(0)

    filename = f"invoice_{invoice.bill_number}.pdf"
    return send_file(buffer, as_attachment=True, download_name=filename, mimetype='application/pdf')