import os
from flask import Flask, redirect, url_for, request, flash
from .extentions import db, login_manager
from .models import User


def create_app(config_class=None):
    app = Flask(__name__, instance_relative_config=False)

    if config_class:
        app.config.from_object(config_class)
    else:
        from config import Config
        app.config.from_object(Config)

    # Ensure upload folder exists
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    # Init extensions
    db.init_app(app)
    login_manager.init_app(app)
    from .extentions import csrf
    csrf.init_app(app)

    # Ensure templates can safely call `csrf_token()` even if Flask-WTF isn't installed.
    # If Flask-WTF is available, use its generate_csrf to return a real token; otherwise provide a harmless stub.
    try:
        from flask_wtf.csrf import generate_csrf
        app.jinja_env.globals['csrf_token'] = lambda: generate_csrf()
    except Exception:
        app.jinja_env.globals['csrf_token'] = lambda: ''

    # Handle missing/invalid CSRF tokens gracefully and show a friendly message
    try:
        from flask_wtf.csrf import CSRFError

        @app.errorhandler(CSRFError)
        def handle_csrf(e):
            flash('Form validation failed due to missing or invalid CSRF token. Please refresh the page and try again.', 'danger')
            # Try to send the user back to the referring page or trader registration as a fallback
            return redirect(request.referrer or url_for('auth.register_trader'))
    except Exception:
        # If flask_wtf is unavailable for some reason, skip adding the handler
        pass

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from .auth import auth_bp
    from .main import main_bp
    from .farmer import farmer_bp
    from .trader import trader_bp
    from .cart import cart_bp
    from .orders import orders_bp
    from .feedback import feedback_bp
    from .admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(farmer_bp)
    # Register both trader and legacy retailer blueprints so URL helpers
    # referencing either `trader` or `retailer` endpoints will work.
    app.register_blueprint(trader_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(feedback_bp)
    app.register_blueprint(admin_bp)

    # Create any missing tables automatically in development to avoid runtime errors
    try:
        with app.app_context():
            db.create_all()
    except Exception:
        # If something goes wrong, don't crash the app on startup; the admin can run migrations
        pass

    return app