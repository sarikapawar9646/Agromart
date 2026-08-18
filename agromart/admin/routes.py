from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import current_user
from ..extentions import db
from ..models import User, Product, Order, OrderItem, Rating
from ..utils.decorators import roles_required
from . import admin_bp
from datetime import datetime, timedelta
from sqlalchemy import func, extract


def _admin_only():
    if not (current_user.is_authenticated and current_user.is_admin):
        abort(403)


@admin_bp.route("/dashboard")
@roles_required("admin")
def dashboard():
    # Basic counts
    users_count = User.query.count()
    farmers_count = User.query.filter_by(role="farmer").count()
    traders_count = User.query.filter_by(role="trader").count()
    products_count = Product.query.count()
    orders_count = Order.query.count()

    # Revenue calculations
    total_revenue = db.session.query(func.sum(Order.total_amount)).scalar() or 0
    confirmed_revenue = db.session.query(func.sum(Order.total_amount)).filter(Order.status == 'Confirmed').scalar() or 0

    # Active products and users
    active_products_count = Product.query.filter_by(is_active=True).count()
    active_users_count = User.query.filter_by(is_active=True).count()
    active_farmers_count = User.query.filter_by(role="farmer", is_active=True).count()
    active_traders_count = User.query.filter_by(role="trader", is_active=True).count()

    # Recent activity (last 30 days)
    thirty_days_ago = datetime.utcnow() - timedelta(days=30)
    recent_orders_count = Order.query.filter(Order.created_at >= thirty_days_ago).count()
    recent_users_count = User.query.filter(User.created_at >= thirty_days_ago).count()
    recent_products_count = Product.query.filter(Product.created_at >= thirty_days_ago).count()

    # Monthly revenue for the last 6 months
    monthly_revenue = []
    for i in range(5, -1, -1):
        month_start = datetime.utcnow().replace(day=1) - timedelta(days=i*30)
        month_end = month_start.replace(day=1) + timedelta(days=30)
        month_revenue = db.session.query(func.sum(Order.total_amount)).filter(
            Order.created_at >= month_start,
            Order.created_at < month_end
        ).scalar() or 0
        monthly_revenue.append({
            'month': month_start.strftime('%b %Y'),
            'revenue': float(month_revenue)
        })

    # Calculate max revenue for chart scaling
    max_monthly_revenue = max([month['revenue'] for month in monthly_revenue]) if monthly_revenue else 1

    # Top performing farmers (by revenue)
    top_farmers = db.session.query(
        User.name,
        User.email,
        func.count(Product.id).label('products_count'),
        func.sum(OrderItem.quantity * OrderItem.unit_price).label('total_revenue')
    ).join(Product, User.id == Product.farmer_id)\
     .join(OrderItem, Product.id == OrderItem.product_id)\
     .group_by(User.id, User.name, User.email)\
     .order_by(func.sum(OrderItem.quantity * OrderItem.unit_price).desc())\
     .limit(5).all()

    # Top performing products
    top_products = db.session.query(
        Product.name,
        User.name.label('farmer_name'),
        func.sum(OrderItem.quantity).label('total_sold'),
        func.sum(OrderItem.quantity * OrderItem.unit_price).label('total_revenue')
    ).join(OrderItem, Product.id == OrderItem.product_id)\
     .join(User, Product.farmer_id == User.id)\
     .group_by(Product.id, Product.name, User.name)\
     .order_by(func.sum(OrderItem.quantity * OrderItem.unit_price).desc())\
     .limit(5).all()

    # Order status distribution
    order_status_counts = db.session.query(
        Order.status,
        func.count(Order.id).label('count')
    ).group_by(Order.status).all()

    # Average ratings
    avg_rating = db.session.query(func.avg(Rating.rating)).scalar() or 0

    # Recent orders for activity feed
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()

    # Recent confirmed orders
    confirmed_orders = Order.query.filter_by(status="Confirmed").order_by(Order.updated_at.desc()).limit(5).all()

    return render_template(
        "admin/dashboard.html",
        users_count=users_count,
        farmers_count=farmers_count,
        traders_count=traders_count,
        products_count=products_count,
        orders_count=orders_count,
        total_revenue=total_revenue,
        confirmed_revenue=confirmed_revenue,
        active_products_count=active_products_count,
        active_users_count=active_users_count,
        active_farmers_count=active_farmers_count,
        active_traders_count=active_traders_count,
        recent_orders_count=recent_orders_count,
        recent_users_count=recent_users_count,
        recent_products_count=recent_products_count,
        monthly_revenue=monthly_revenue,
        max_monthly_revenue=max_monthly_revenue,
        top_farmers=top_farmers,
        top_products=top_products,
        order_status_counts=order_status_counts,
        avg_rating=round(avg_rating, 1) if avg_rating else 0,
        recent_orders=recent_orders,
        confirmed_orders=confirmed_orders,
    )


@admin_bp.route("/users")
@roles_required("admin")
def users():
    users_list = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=users_list)


@admin_bp.route('/farmers/pending')
@roles_required('admin')
def pending_farmers():
    farmers = User.query.filter_by(role='farmer', is_approved=False).order_by(User.created_at.desc()).all()
    return render_template('admin/pending_farmers.html', farmers=farmers)


@admin_bp.route('/farmers/<int:user_id>/approve', methods=['POST'])
@roles_required('admin')
def approve_farmer(user_id):
    user = User.query.get_or_404(user_id)
    user.is_approved = True
    user.is_active = True
    db.session.commit()
    flash('Farmer approved and activated.', 'success')
    return redirect(url_for('admin.pending_farmers'))


@admin_bp.route('/farmers/<int:user_id>/reject', methods=['POST'])
@roles_required('admin')
def reject_farmer(user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    flash('Farmer registration rejected and removed.', 'danger')
    return redirect(url_for('admin.pending_farmers'))

@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@roles_required("admin")
def toggle_user(user_id):
    user = User.query.get_or_404(user_id)
    if user.id == current_user.id:
        flash("You cannot deactivate yourself.", "warning")
        return redirect(url_for("admin.users"))

    user.is_active = not user.is_active
    db.session.commit()
    flash("User status updated.", "success")
    return redirect(url_for("admin.users"))


@admin_bp.route("/products")
@roles_required("admin")
def products():
    products_list = Product.query.join(User, Product.farmer_id == User.id).order_by(Product.created_at.desc()).all()
    return render_template("admin/products.html", products=products_list)


@admin_bp.route("/products/<int:product_id>/toggle", methods=["POST"])
@roles_required("admin")
def toggle_product(product_id):
    product = Product.query.get_or_404(product_id)
    product.is_active = not product.is_active
    db.session.commit()
    flash("Product status updated.", "success")
    return redirect(url_for("admin.products"))


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@roles_required("admin")
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)
    
    # Delete associated order items to avoid foreign key constraint
    OrderItem.query.filter_by(product_id=product_id).delete()
    
    db.session.delete(product)
    db.session.commit()
    flash("Product deleted successfully.", "success")
    return redirect(url_for("admin.products"))


@admin_bp.route("/orders")
@roles_required("admin")
def orders():
    orders_list = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin/orders.html", orders=orders_list)