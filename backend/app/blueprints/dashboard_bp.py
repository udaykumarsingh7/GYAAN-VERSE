from flask import Blueprint, g, jsonify

from app.middleware.auth import require_auth
from app.services.dashboard_service import get_dashboard_overview

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.get("/dashboard")
@require_auth
def get_dashboard():
    """Return aggregated overview metrics for the signed-in student (FR-02)."""
    overview = get_dashboard_overview(g.uid)
    return jsonify({"dashboard": overview})
