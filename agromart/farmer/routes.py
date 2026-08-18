import os
from flask import render_template, request, redirect, url_for, flash, current_app, abort
from flask_login import current_user
from werkzeug.utils import secure_filename
from ..extentions import db
from ..models import Product, OrderItem, Order, User
from ..utils.decorators import roles_required
from . import farmer_bp


@farmer_bp.route("/dashboard")
@roles_required("farmer")
def dashboard():
    # Get farmer's products
    products = Product.query.filter_by(farmer_id=current_user.id).all()
    products_count = len(products)
    active_products_count = len([p for p in products if p.is_active])

    # Get order statistics
    product_ids = [p.id for p in products]
    if product_ids:
        # All order items for this farmer's products, grouped by order status
        confirmed_items = (
            OrderItem.query
            .join(Order)
            .filter(OrderItem.product_id.in_(product_ids), Order.status == 'Confirmed')
            .all()
        )
        pending_items = (
            OrderItem.query
            .join(Order)
            .filter(OrderItem.product_id.in_(product_ids), Order.status == 'Pending')
            .all()
        )
        cancelled_items = (
            OrderItem.query
            .join(Order)
            .filter(OrderItem.product_id.in_(product_ids), Order.status == 'Cancelled')
            .all()
        )

        confirmed_order_ids = {item.order_id for item in confirmed_items}
        pending_order_ids = {item.order_id for item in pending_items}
        cancelled_order_ids = {item.order_id for item in cancelled_items}

        total_orders = len(confirmed_order_ids)
        pending_orders_count = len(pending_order_ids)
        cancelled_orders_count = len(cancelled_order_ids)

        # Calculate total sales from confirmed orders only
        total_sales = sum(item.quantity * item.unit_price for item in confirmed_items)

        # Calculate average order value for confirmed orders
        avg_order_value = total_sales / max(total_orders, 1)

        # Get recent orders (last 5) excluding cancelled
        recent_order_items = (
            OrderItem.query
            .join(Order)
            .filter(OrderItem.product_id.in_(product_ids), Order.status.in_(['Pending', 'Confirmed']))
            .order_by(Order.created_at.desc())
            .limit(5)
            .all()
        )
    else:
        total_orders = 0
        pending_orders_count = 0
        cancelled_orders_count = 0
        total_sales = 0
        avg_order_value = 0
        recent_order_items = []

    # Get recent products (last 3)
    recent_products = (
        Product.query
        .filter_by(farmer_id=current_user.id)
        .order_by(Product.created_at.desc())
        .limit(3)
        .all()
    )

    # Calculate average rating
    avg_rating = None
    if products:
        ratings = []
        for product in products:
            if product.ratings:
                ratings.extend([r.rating for r in product.ratings])
        if ratings:
            avg_rating = round(sum(ratings) / len(ratings), 1)

    # Get traders who confirmed orders for this farmer's products
    confirmed_traders = (
        db.session.query(User)
        .join(Order, User.id == Order.trader_id)
        .join(OrderItem, Order.id == OrderItem.order_id)
        .filter(Order.status == "Confirmed", OrderItem.product_id.in_(product_ids))
        .distinct()
        .all()
        if product_ids else []
    )

    return render_template(
        "farmer/dashboard.html",
        products_count=products_count,
        active_products_count=active_products_count,
        total_orders=total_orders,
        pending_orders_count=pending_orders_count,
        cancelled_orders_count=cancelled_orders_count,
        total_sales=total_sales,
        avg_order_value=avg_order_value,
        recent_products=recent_products,
        recent_order_items=recent_order_items,
        avg_rating=avg_rating,
        confirmed_traders=confirmed_traders,
    )


@farmer_bp.route("/products")
@roles_required("farmer")
def my_products():
    products = Product.query.filter_by(farmer_id=current_user.id).all()
    return render_template("farmer/products.html", products=products)


@farmer_bp.route("/products/new", methods=["GET", "POST"])
@roles_required("farmer")
def add_product():
    if request.method == "POST":
        name = request.form.get("name")
        description = request.form.get("description")
        category = request.form.get("category")
        price = float(request.form.get("price") or 0)
        quantity = int(request.form.get("quantity") or 0)

        # Check minimum quantity based on category
        min_quantity = 50 if category in ['Fruits', 'Grains', 'Vegetables'] else 100
        if quantity < min_quantity:
            flash(f"Minimum quantity for {category} is {min_quantity} kg.", "danger")
            return render_template("farmer/product_form.html", product=None)

        image_file = request.files.get("image")
        image_filename = None
        if image_file and image_file.filename:
            filename = secure_filename(image_file.filename)
            image_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            image_file.save(image_path)
            image_filename = filename

        product = Product(
            name=name,
            description=description,
            category=category,
            price=price,
            quantity_available=quantity,
            image_filename=image_filename,
            farmer_id=current_user.id,
        )
        db.session.add(product)
        db.session.commit()
        flash("Product added successfully.", "success")
        return redirect(url_for("farmer.my_products"))

    return render_template("farmer/product_form.html", product=None)


@farmer_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@roles_required("farmer")
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)
    if product.farmer_id != current_user.id:
        abort(403)

    if request.method == "POST":
        product.name = request.form.get("name")
        product.description = request.form.get("description")
        product.category = request.form.get("category")
        product.price = float(request.form.get("price") or 0)
        product.quantity_available = int(request.form.get("quantity") or 0)

        # Check minimum quantity based on category
        min_quantity = 50 if product.category in ['Fruits', 'Grains', 'Vegetables'] else 100
        if product.quantity_available < min_quantity:
            flash(f"Minimum quantity for {product.category} is {min_quantity} kg.", "danger")
            return render_template("farmer/product_form.html", product=product)

        image_file = request.files.get("image")
        if image_file and image_file.filename:
            filename = secure_filename(image_file.filename)
            image_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
            image_file.save(image_path)
            product.image_filename = filename

        db.session.commit()
        flash("Product updated successfully.", "success")
        return redirect(url_for("farmer.my_products"))

    return render_template("farmer/product_form.html", product=product)


@farmer_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@roles_required("farmer")
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    if product.farmer_id != current_user.id:
        abort(403)

    # Delete associated order items to avoid foreign key constraint
    OrderItem.query.filter_by(product_id=product_id).delete()

    db.session.delete(product)
    db.session.commit()
    flash("Product deleted.", "info")
    return redirect(url_for("farmer.my_products"))


@farmer_bp.route("/orders")
@roles_required("farmer")
def farmer_orders():
    # All order items for this farmer's products
    products = Product.query.filter_by(farmer_id=current_user.id).all()
    product_ids = [p.id for p in products]
    order_items = (
        OrderItem.query.filter(OrderItem.product_id.in_(product_ids))
        .join(Order)
        .order_by(Order.created_at.desc())
        .all()
        if product_ids
        else []
    )

    # Group by order
    orders_dict = {}
    for item in order_items:
        order_id = item.order_id
        if order_id not in orders_dict:
            orders_dict[order_id] = {'order': item.order, 'items': []}
        orders_dict[order_id]['items'].append(item)

    orders = list(orders_dict.values())
    return render_template("farmer/orders.html", orders=orders)