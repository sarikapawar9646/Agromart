from flask import render_template
from flask_login import current_user
from ..models import Order, Product, User
from ..extentions import db
from ..utils.decorators import roles_required
from . import retailer_bp


@retailer_bp.route("/dashboard")
@roles_required("trader")
def dashboard():
    orders = (
        Order.query.filter_by(trader_id=current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    confirmed_orders = [o for o in orders if o.status == 'Confirmed']
    pending_orders = [o for o in orders if o.status == 'Pending']
    cancelled_orders = [o for o in orders if o.status == 'Cancelled']

    total_spent = sum(o.total_amount for o in confirmed_orders)

    # Get products grouped by farmer
    farmers_products = (
        db.session.query(User, Product)
        .join(Product, User.id == Product.farmer_id)
        .filter(Product.is_active == True)
        .order_by(User.name, Product.name)
        .all()
    )

    farmers = {}
    for farmer, product in farmers_products:
        if farmer.id not in farmers:
            farmers[farmer.id] = {'farmer': farmer, 'products': []}
        farmers[farmer.id]['products'].append(product)

    return render_template(
        "retailer/dashboard.html", 
        orders_count=len(orders),
        confirmed_orders_count=len(confirmed_orders),
        pending_orders_count=len(pending_orders),
        cancelled_orders_count=len(cancelled_orders),
        total_spent=total_spent,
        farmers=list(farmers.values())
    )


@retailer_bp.route("/orders")
@roles_required("trader")
def my_orders():
    orders = (
        Order.query.filter_by(trader_id=current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return render_template("retailer/orders.html", orders=orders)