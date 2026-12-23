from typing import Any

from flask import Flask, current_app

try:
    from supabase import Client, create_client
except ImportError:  # pragma: no cover - surfaced clearly at runtime
    Client = Any  # type: ignore[misc,assignment]
    create_client = None  # type: ignore[assignment]


class ApiError(Exception):
    """Structured API error rendered consistently by Flask error handlers."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def init_supabase(app: Flask) -> None:
    """Initialize Supabase admin client once if credentials are provided."""
    if create_client is None:
        app.logger.warning("supabase package is not installed.")
        return

    url = app.config.get("SUPABASE_URL", "").strip()
    service_key = app.config.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()

    if url and service_key and not url.startswith("https://your-"):
        app.extensions["supabase_admin"] = create_client(url, service_key)
        app.logger.info("Supabase admin client initialized.")
    else:
        app.logger.warning(
            "Supabase credentials not configured. Set SUPABASE_URL and "
            "SUPABASE_SERVICE_ROLE_KEY in backend/.env."
        )


def is_supabase_ready() -> bool:
    """Return True when Supabase is initialized or mocked for testing."""
    if current_app.config.get("SUPABASE_AUTH_VERIFIER") and current_app.config.get(
        "SUPABASE_CLIENT"
    ):
        return True
    return "supabase_admin" in current_app.extensions


def get_supabase_admin() -> Any:
    """Return Supabase admin client (or injected test double)."""
    override = current_app.config.get("SUPABASE_CLIENT")
    if override is not None:
        return override

    client = current_app.extensions.get("supabase_admin")
    if client is None:
        raise ApiError(
            503,
            "SUPABASE_NOT_CONFIGURED",
            "Supabase is not configured on the server.",
        )
    return client


def verify_id_token(token: str) -> dict[str, Any]:
    """Verify a Supabase JWT access token and return user claims."""
    override = current_app.config.get("SUPABASE_AUTH_VERIFIER")
    if override is not None:
        return override(token)

    client = get_supabase_admin()
    user_response = client.auth.get_user(token)
    user = getattr(user_response, "user", None)
    if user is None:
        raise ValueError("Invalid or expired Supabase token.")

    metadata = getattr(user, "user_metadata", None) or {}
    return {
        "uid": user.id,
        "email": getattr(user, "email", "") or "",
        "name": metadata.get("full_name", "") or metadata.get("name", ""),
    }
