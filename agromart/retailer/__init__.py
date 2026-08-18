from flask import Blueprint

retailer_bp = Blueprint("retailer", __name__, url_prefix="/retailer")

from . import routes  # noqa

from . import routes  # noqa