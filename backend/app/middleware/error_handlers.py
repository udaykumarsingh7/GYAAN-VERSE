from flask import Flask, jsonify
from pydantic import ValidationError
from werkzeug.exceptions import HTTPException

from app.extensions import ApiError


def error_response(status_code: int, code: str, message: str):
    """Build the standard StudyAI JSON error envelope."""
    return jsonify({"error": {"code": code, "message": message}}), status_code


def register_error_handlers(app: Flask) -> None:
    """Register global JSON error handlers for the Flask app."""

    @app.errorhandler(ApiError)
    def handle_api_error(exc: ApiError):
        return error_response(exc.status_code, exc.code, exc.message)

    @app.errorhandler(ValidationError)
    def handle_validation_error(exc: ValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(p) for p in first.get("loc", []))
        msg = first.get("msg", "Invalid request data.")
        detail = f"{field}: {msg}" if field else msg
        return error_response(400, "VALIDATION_ERROR", detail)

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        code = exc.name.upper().replace(" ", "_") if exc.name else "HTTP_ERROR"
        message = exc.description or "Request failed."
        return error_response(exc.code or 500, code, message)

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        app.logger.exception("Unhandled server error: %s", exc)
        return error_response(
            500,
            "INTERNAL_SERVER_ERROR",
            "An unexpected error occurred. Please try again.",
        )
