from flask import Blueprint

trader_bp = Blueprint("trader", __name__, url_prefix="/trader")

from . import routes  # noqa
