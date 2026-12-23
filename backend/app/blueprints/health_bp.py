from flask import Blueprint, current_app, jsonify

from app.extensions import is_supabase_ready

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def health_check():
    """Public health check endpoint."""
    supabase_ready = is_supabase_ready()
    integrations = {
        "supabase_configured": supabase_ready,
        "groq_configured": bool(current_app.config.get("GROQ_API_KEY")),
    }
    if not supabase_ready:
        issue = current_app.extensions.get("supabase_issue")
        if issue:
            integrations["supabase_issue"] = issue

    return jsonify(
        {
            "status": "ok",
            "service": "studyai-backend",
            "version": "1.0.0",
            "environment": current_app.config.get("FLASK_ENV", "development"),
            "integrations": integrations,
        }
    )
