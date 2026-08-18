from flask import Blueprint

farmer_bp = Blueprint("farmer", __name__, url_prefix="/farmer")

from . import routes  # noqa

from . import routes  # noqa