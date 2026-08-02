"""
API categories blueprint - list of active expense categories.

Endpoint:
- GET /api/categories
"""
from flask import Blueprint

from database.queries import get_categories

from .utils import api_login_required

categories_api_bp = Blueprint("api_categories", __name__, url_prefix="/categories")


@categories_api_bp.route("", methods=["GET"])
@categories_api_bp.route("/", methods=["GET"])
@api_login_required
def list_categories():
    """Return all active expense categories."""
    categories = get_categories()
    return {"data": categories, "meta": {}}
