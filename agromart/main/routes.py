from flask import render_template, request
from . import main_bp
from ..models import Product


@main_bp.route("/")
def index():
    # Get latest products for featured section
    latest_products = (
        Product.query.filter_by(is_active=True)
        .order_by(Product.created_at.desc())
        .limit(8)
        .all()
    )

    # Get products grouped by category
    categories = ['Vegetables', 'Fruits', 'Grains', 'Others']
    categorized_products = {}

    for category in categories:
        products = (
            Product.query.filter_by(is_active=True, category=category)
            .order_by(Product.created_at.desc())
            .limit(4)
            .all()
        )
        if products:  # Only include categories that have products
            categorized_products[category] = products

    return render_template("main/index.html", products=latest_products, categorized_products=categorized_products)


@main_bp.route("/products")
def product_list():
    category = request.args.get("category")
    q = request.args.get("q")

    query = Product.query.filter_by(is_active=True)

    if category:
        query = query.filter(Product.category == category)

    if q:
        search = f"%{q}%"
        query = query.filter(Product.name.ilike(search))

    products = query.order_by(Product.created_at.desc()).all()
    return render_template("main/product_list.html", products=products)


@main_bp.route("/products/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    min_quantity = 50 if product.category in ['Fruits', 'Grains', 'Vegetables'] else 100
    return render_template("main/product_detail.html", product=product, min_quantity=min_quantity)