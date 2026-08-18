from flask import render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from ..extentions import db
from ..models import Product, Rating, OrderItem, Order
from ..utils.decorators import roles_required
from . import feedback_bp


@feedback_bp.route("/product/<int:product_id>/add", methods=["GET", "POST"])
@roles_required("trader")
def rate_product(product_id):
    product = Product.query.get_or_404(product_id)

    # Optional: check if user bought this product before rating
    purchased = (
        db.session.query(OrderItem)
        .join(Order)
        .filter(
            Order.trader_id == current_user.id,
            OrderItem.product_id == product_id,
        )
        .first()
    )
    if not purchased:
        # Provide a helpful message and redirect instead of a generic 403 forbidden page
        flash('You must purchase this product before leaving a rating.', 'warning')
        return redirect(url_for('main.product_detail', product_id=product_id))

    rating_obj = Rating.query.filter_by(
        product_id=product_id, trader_id=current_user.id
    ).first()

    if request.method == "POST":
        rating_value = int(request.form.get("rating") or 0)
        comment = request.form.get("comment")

        if rating_value < 1 or rating_value > 5:
            flash("Rating must be between 1 and 5.", "danger")
            return render_template(
                "feedback/rating_form.html", product=product, rating=rating_obj
            )

        if rating_obj:
            rating_obj.rating = rating_value
            rating_obj.comment = comment
        else:
            rating_obj = Rating(
                product_id=product_id,
                trader_id=current_user.id,
                rating=rating_value,
                comment=comment,
            )
            db.session.add(rating_obj)
        db.session.commit()
        flash("Thank you for your feedback.", "success")
        return redirect(url_for("main.product_detail", product_id=product_id))

    return render_template(
        "feedback/rating_form.html", product=product, rating=rating_obj
    )