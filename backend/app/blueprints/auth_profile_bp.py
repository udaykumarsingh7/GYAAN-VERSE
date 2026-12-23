from flask import Blueprint, g, jsonify, request

from app.extensions import ApiError
from app.middleware.auth import require_auth
from app.schemas.profile import ProfileUpdateRequest
from app.services.profile_service import get_or_create_profile, update_profile

auth_profile_bp = Blueprint("auth_profile", __name__)


@auth_profile_bp.get("/profile")
@require_auth
def get_profile():
    """Return the authenticated student's profile (FR-01)."""
    display_name = g.token_claims.get("name", "")
    profile = get_or_create_profile(g.uid, g.email, display_name)
    return jsonify({"profile": profile})


@auth_profile_bp.patch("/profile")
@require_auth
def patch_profile():
    """Update allowed fields on the authenticated student's profile (FR-01)."""
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a valid JSON object.")

    payload = ProfileUpdateRequest.model_validate(body)
    display_name = g.token_claims.get("name", "")
    updated = update_profile(g.uid, g.email, payload, display_name)
    return jsonify({"profile": updated})
