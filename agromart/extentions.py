from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# Import CSRFProtect if available; otherwise provide a no-op fallback so the app can still import
try:
    from flask_wtf import CSRFProtect
except Exception:
    class _NoopCSRF:
        def init_app(self, app):
            # When Flask-WTF isn't installed, provide a no-op object so the app can still import.
            pass
    csrf = _NoopCSRF()
else:
    csrf = CSRFProtect()

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "warning"