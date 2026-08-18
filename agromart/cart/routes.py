from flask import (
    render_template,
    redirect,
    url_for,
    request,
    flash,
)
from flask_login import current_user
from ..extentions import db
    # note: make sure imports paths are correct
from ..models import CartItem, Product, Order, OrderItem, Transaction
from ..utils.decorators import roles_required
from . import cart_bp


def _calculate_cart_total(cart_items):
    return sum(item.product.price * item.quantity for item in cart_items)


@cart_bp.route("/")
@roles_required("trader")
def view_cart():
    cart_items = (
        CartItem.query.filter_by(user_id=current_user.id)
        .join(Product)
        .all()
    )
    total = _calculate_cart_total(cart_items)
    return render_template("cart/cart.html", cart_items=cart_items, total=total)


@cart_bp.route("/add/<int:product_id>", methods=["POST"])
@roles_required("trader")
def add_to_cart(product_id):
    product = Product.query.get_or_404(product_id)
    if not product.is_active:
        flash("Product is not available.", "warning")
        return redirect(url_for("main.product_detail", product_id=product_id))

    quantity = int(request.form.get("quantity") or 1)

    min_order = 50 if product.category in ['Fruits', 'Grains', 'Vegetables'] else 100
    if quantity < min_order:
        flash(f"Minimum order quantity for {product.category} is {min_order} kg.", "danger")
        return redirect(url_for("main.product_detail", product_id=product_id))

    item = CartItem.query.filter_by(
        user_id=current_user.id, product_id=product_id
    ).first()
    if item:
        item.quantity += quantity
    else:
        item = CartItem(
            user_id=current_user.id, product_id=product_id, quantity=quantity
        )
        db.session.add(item)

    db.session.commit()
    flash("Product added to cart.", "success")
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/update/<int:item_id>", methods=["POST"])
@roles_required("trader")
def update_cart_item(item_id):
    item = CartItem.query.get_or_404(item_id)
    if item.user_id != current_user.id:
        return redirect(url_for("cart.view_cart"))

    quantity = int(request.form.get("quantity") or 1)
    min_order = 50 if item.product.category in ['Fruits', 'Grains', 'Vegetables'] else 100
    if quantity > 0 and quantity < min_order:
        flash(f"Minimum quantity for {item.product.category} is {min_order} kg.", "danger")
        return redirect(url_for("cart.view_cart"))
    if quantity <= 0:
        db.session.delete(item)
    else:
        item.quantity = quantity

    db.session.commit()
    flash("Cart updated.", "success")
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/remove/<int:item_id>", methods=["POST"])
@roles_required("trader")
def remove_cart_item(item_id):
    item = CartItem.query.get_or_404(item_id)
    if item.user_id == current_user.id:
        db.session.delete(item)
        db.session.commit()
        flash("Item removed from cart.", "info")
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/checkout", methods=["GET", "POST"])
@roles_required("trader")
def checkout():
    cart_items = (
        CartItem.query.filter_by(user_id=current_user.id)
        .join(Product)
        .all()
    )
    if not cart_items:
        flash("Your cart is empty.", "warning")
        return redirect(url_for("main.product_list"))

    if request.method == "POST":
        payment_method = request.form.get("payment_method", "COD")

        total_amount = _calculate_cart_total(cart_items)

        order = Order(
            trader_id=current_user.id,
            total_amount=total_amount,
            status="Pending",
            payment_method=payment_method,
        )
        db.session.add(order)
        db.session.flush()  # get order.id

        for item in cart_items:
            if item.quantity > item.product.quantity_available:
                flash(
                    f"Insufficient stock for {item.product.name}.", "danger"
                )
                db.session.rollback()
                return redirect(url_for("cart.view_cart"))

            order_item = OrderItem(
                order_id=order.id,
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price=item.product.price,
            )
            # reduce stock
            item.product.quantity_available -= item.quantity
            db.session.add(order_item)

        # Mock payment processing
        if payment_method == "Online":
            payment_status = "Success"
            transaction_status = "Success"
        else:
            payment_status = "COD"
            transaction_status = "Pending"

        order.payment_status = payment_status
        order.status = "Confirmed" if payment_status in ("Success", "COD") else "Pending"

        transaction = Transaction(
            order_id=order.id,
            amount=total_amount,
            status=transaction_status,
            transaction_reference=f"MOCK-{order.id}",
        )
        db.session.add(transaction)

        # clear cart
        for item in cart_items:
            db.session.delete(item)

        db.session.commit()
        flash("Order placed successfully.", "success")
        return redirect(url_for("trader.my_orders"))

    total = _calculate_cart_total(cart_items)
    return render_template("cart/cart.html", cart_items=cart_items, total=total, checkout=True)