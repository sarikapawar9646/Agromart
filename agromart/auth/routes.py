from flask import render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
# Optional dependency: email_validator provides robust email parsing and validation.
# Provide a lightweight fallback to avoid import-time crashes if the package is not installed.
try:
    from email_validator import validate_email, EmailNotValidError
except Exception:
    import re as _re

    class EmailNotValidError(ValueError):
        pass

    def validate_email(email, check_deliverability=False):
        if not _re.match(r"[^@]+@[^@]+\.[^@]+", email):
            raise EmailNotValidError("Invalid email")
        return {"email": email}

import re
from ..extentions import db
from ..models import User
from . import auth_bp


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.index"))

    if request.method == "POST":
        email = request.form.get("email").strip().lower()
        password = request.form.get("password")

        user = User.query.filter_by(email=email).first()
        # If password matches, allow login regardless of active/approval status per configuration
        if user and user.check_password(password):
            # Admin still needs to match the special admin email rule
            if user.role == "admin" and user.email not in ("admin@gmail.com", "admin12@gmail.com"):
                flash("Invalid email or password.", "danger")
                return render_template("auth/login.html")

            # Login the user immediately
            login_user(user)
            flash("Logged in successfully.", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("main.index"))
        else:
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html")

    return render_template("auth/login.html")


def _register_user(role):
    # Generic registration used for non-farmer roles (e.g., trader)
    if request.method == "POST":
        name = request.form.get("name")
        email = request.form.get("email").strip().lower()
        phone = request.form.get("phone")
        address = request.form.get("address")
        password = request.form.get("password")
        confirm = request.form.get("confirm")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template(f"auth/register_{role}.html")

        # Validate email format
        try:
            # Validate syntax only; skip deliverability checks to avoid DNS/MX lookup failures in dev/tests
            validate_email(email, check_deliverability=False)
        except EmailNotValidError:
            flash('Please enter a valid email address.', 'danger')
            return render_template(f"auth/register_{role}.html")

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return render_template(f"auth/register_{role}.html")

        # Validate phone: if provided, ensure exactly 10 digits
        if phone:
            phone_clean = ''.join(ch for ch in phone if ch.isdigit())
            if len(phone_clean) != 10:
                flash('Phone number must be exactly 10 digits.', 'danger')
                return render_template(f"auth/register_{role}.html")
            phone = phone_clean

        # Validate password strength: at least 6 chars, contains letter and digit
        if len(password) < 6 or not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
            flash('Password must be at least 6 characters and include letters and numbers.', 'danger')
            return render_template(f"auth/register_{role}.html")

        user = User(name=name, email=email, phone=phone, address=address, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash(f"{role.capitalize()} registered successfully. Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template(f"auth/register_{role}.html")


@auth_bp.route("/register/farmer", methods=["GET", "POST"])
def register_farmer():
    # Prefer using the WTForms-based form, but if WTForms/Flask-WTF isn't available
    # render a plain HTML fallback to avoid crashing the page (useful for minimal dev setups).
    try:
        from .forms import FarmerRegistrationForm
    except Exception:
        # No forms available; handle POST data manually and render fallback template without `form`
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password')
            confirm = request.form.get('confirm')
            phone = request.form.get('phone')
            village = request.form.get('village')
            taluka = request.form.get('taluka')
            district = request.form.get('district')

            if password != confirm:
                flash('Passwords do not match.', 'danger')
                return render_template('auth/register_farmer.html')

            # Basic email check (more robust checks live in the form)
            if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
                flash('Please enter a valid email address.', 'danger')
                return render_template('auth/register_farmer.html')

            if User.query.filter_by(email=email).first():
                flash('Email already registered.', 'warning')
                return render_template('auth/register_farmer.html')

            if district.lower() != 'solapur':
                flash('Registration is restricted to farmers from Solapur district only.', 'danger')
                return render_template('auth/register_farmer.html')

            user = User(name=name, email=email, phone=phone, role='farmer', village=village, taluka=taluka, district=district, is_active=True, is_approved=True)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            flash('Farmer registered successfully. Please log in.', 'success')
            return redirect(url_for('auth.login'))

        return render_template('auth/register_farmer.html')

    # If WTForms is available use it for validation and rendering
    form = FarmerRegistrationForm()

    if form.validate_on_submit():
        name = form.name.data.strip()
        email = form.email.data.strip().lower()
        phone = form.phone.data.strip() if form.phone.data else None
        address = form.address.data.strip() if form.address.data else None
        village = form.village.data.strip()
        taluka = form.taluka.data.strip()
        district = form.district.data.strip()
        password = form.password.data

        # district validation enforced by form, but double-check
        if district.lower() != 'solapur':
            flash('Registration is restricted to farmers from Solapur district only.', 'danger')
            return render_template('auth/register_farmer.html', form=form)

        # New farmers are activated immediately (no admin approval required)
        user = User(name=name, email=email, phone=phone, address=address, role='farmer', village=village, taluka=taluka, district=district, is_active=True, is_approved=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Farmer registered successfully. Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_farmer.html', form=form)



@auth_bp.route("/register/trader", methods=["GET", "POST"])
def register_trader():
    """Trader registration using a WTForms form so CSRF and validation are handled
    consistently (mirrors the farmer registration flow)."""
    from .forms import TraderRegistrationForm
    form = TraderRegistrationForm()

    if form.validate_on_submit():
        name = form.name.data.strip()
        email = form.email.data.strip().lower()
        phone = form.phone.data.strip() if form.phone.data else None
        address = form.address.data.strip() if form.address.data else None
        password = form.password.data

        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "warning")
            return render_template('auth/register_trader.html', form=form)

        if len(password) < 6 or not re.search(r'[A-Za-z]', password) or not re.search(r'\d', password):
            flash('Password must be at least 6 characters and include letters and numbers.', 'danger')
            return render_template('auth/register_trader.html', form=form)

        user = User(name=name, email=email, phone=phone, address=address, role='trader', is_active=True)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        flash('Trader registered successfully. Please log in.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('auth/register_trader.html', form=form)


@auth_bp.route("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
        flash("Logged out successfully.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route('/forgot-password/<role>', methods=['GET', 'POST'])
def forgot_password(role):
    role = role.lower()
    # Accept both legacy 'retailer' and new 'trader' terms
    if role not in ("farmer", "trader", "retailer"):
        flash("Invalid role for password reset.", "danger")
        return redirect(url_for('auth.login'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        roles_to_match = [role]
        if role == 'trader' and 'retailer' not in roles_to_match:
            roles_to_match.append('retailer')
        if role == 'retailer' and 'trader' not in roles_to_match:
            roles_to_match.append('trader')
        user = User.query.filter(User.email == email, User.role.in_(roles_to_match)).first()
        if not user:
            flash('No account found for that email and role.', 'warning')
            return render_template('auth/forgot_password.html', role=role)

        # For this simple implementation we skip sending email and show
        # the reset form directly. In production send a secure token.
        return render_template('auth/reset_password.html', email=email, role=role)

    return render_template('auth/forgot_password.html', role=role)


@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    email = request.form.get('email', '').strip().lower()
    role = request.form.get('role', '').lower()
    password = request.form.get('password')
    confirm = request.form.get('confirm')

    if password != confirm:
        flash('Passwords do not match.', 'danger')
        return render_template('auth/reset_password.html', email=email, role=role)

    roles_to_match = [role]
    if role == 'trader' and 'retailer' not in roles_to_match:
        roles_to_match.append('retailer')
    if role == 'retailer' and 'trader' not in roles_to_match:
        roles_to_match.append('trader')

    user = User.query.filter(User.email == email, User.role.in_(roles_to_match)).first()
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('auth.login'))

    user.set_password(password)
    db.session.commit()
    flash('Password reset successful. Please log in.', 'success')
    return redirect(url_for('auth.login'))