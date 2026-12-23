from flask import Blueprint, g, jsonify, request

from app.extensions import ApiError
from app.middleware.auth import require_auth
from app.schemas.analytics import LogStudySessionRequest
from app.services.analytics_service import get_learning_analytics, log_study_session

analytics_bp = Blueprint("analytics", __name__)


@analytics_bp.get("/analytics")
@require_auth
def get_analytics_route():
    return jsonify({"analytics": get_learning_analytics(g.uid)})


@analytics_bp.post("/analytics/study-session")
@require_auth
def log_study_session_route():
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise ApiError(400, "INVALID_JSON", "Request body must be a valid JSON object.")
    payload = LogStudySessionRequest.model_validate(body)
    session = log_study_session(
        uid=g.uid,
        module=payload.module,
        duration_minutes=payload.duration_minutes,
        document_id=payload.document_id,
    )
    return jsonify({"session": session}), 201
