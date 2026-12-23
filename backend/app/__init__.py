from flask import Flask, make_response, request
from flask_cors import CORS

from app.blueprints.analytics_bp import analytics_bp
from app.blueprints.assistant_bp import assistant_bp
from app.blueprints.auth_profile_bp import auth_profile_bp
from app.blueprints.dashboard_bp import dashboard_bp
from app.blueprints.documents_bp import documents_bp
from app.blueprints.health_bp import health_bp
from app.blueprints.planner_bp import planner_bp
from app.blueprints.quizzes_bp import quizzes_bp
from app.blueprints.study_materials_bp import study_materials_bp
from app.config import Config
from app.extensions import init_supabase
from app.middleware.error_handlers import register_error_handlers


def create_app(config_overrides: dict | None = None) -> Flask:
    """Create and configure the StudyAI Flask application."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    configured_origins = [
        origin.strip().rstrip("/")
        for origin in str(app.config["FRONTEND_ORIGIN"]).split(",")
        if origin.strip()
    ]
    default_origins = [
        "https://gyaan-verse-1.onrender.com",
        "http://localhost:5173",
    ]
    origins = list(dict.fromkeys([*configured_origins, *default_origins]))

    CORS(
        app,
        resources={r"/api/*": {"origins": origins}},
        supports_credentials=True,
        allow_headers=["Authorization", "Content-Type"],
        methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        automatic_options=True,
    )

    @app.before_request
    def handle_cors_preflight():
        if request.method == "OPTIONS" and request.path.startswith("/api/"):
            return make_response("", 204)

    @app.get("/")
    def root_status():
        return {
            "status": "ok",
            "service": "studyai-backend",
            "health": "/api/v1/health",
        }

    if not app.config.get("TESTING"):
        init_supabase(app)

    register_error_handlers(app)

    app.register_blueprint(health_bp, url_prefix="/api/v1")
    app.register_blueprint(auth_profile_bp, url_prefix="/api/v1")
    app.register_blueprint(dashboard_bp, url_prefix="/api/v1")
    app.register_blueprint(documents_bp, url_prefix="/api/v1")
    app.register_blueprint(study_materials_bp, url_prefix="/api/v1")
    app.register_blueprint(assistant_bp, url_prefix="/api/v1")
    app.register_blueprint(quizzes_bp, url_prefix="/api/v1")
    app.register_blueprint(planner_bp, url_prefix="/api/v1")
    app.register_blueprint(analytics_bp, url_prefix="/api/v1")

    return app
