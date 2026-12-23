import os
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


def _normalize_supabase_url(raw_url: str) -> str:
    url = raw_url.strip().strip('"').strip("'").rstrip("/")
    if url.endswith("/rest/v1"):
        url = url[: -len("/rest/v1")].rstrip("/")
    return url


def init_supabase(app: Flask) -> None:
    """Initialize Supabase admin client once if credentials are provided."""
    if create_client is None:
        app.extensions["supabase_issue"] = "supabase package is not installed"
        app.logger.warning("supabase package is not installed.")
        return

    raw_url = (
        app.config.get("SUPABASE_URL")
        or os.getenv("SUPABASE_URL")
        or os.getenv("VITE_SUPABASE_URL")
        or ""
    )
    raw_key = (
        app.config.get("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_SERVICE_ROLE_KEY")
        or os.getenv("SUPABASE_SERVICE_KEY")
        or os.getenv("SUPABASE_KEY")
        or ""
    )

    url = _normalize_supabase_url(str(raw_url))
    service_key = str(raw_key).strip().strip('"').strip("'")

    if (
        url
        and service_key
        and not url.startswith("https://your-")
        and not service_key.startswith("your-")
    ):
        try:
            app.extensions["supabase_admin"] = create_client(url, service_key)
            app.extensions.pop("supabase_issue", None)
            app.logger.info("Supabase admin client initialized.")
        except Exception as exc:
            app.extensions["supabase_issue"] = f"client_init_failed: {type(exc).__name__}"
            app.logger.error("Failed to initialize Supabase admin client: %s", exc)
    else:
        missing = []
        if not url or url.startswith("https://your-"):
            missing.append("SUPABASE_URL")
        if not service_key or service_key.startswith("your-"):
            missing.append("SUPABASE_SERVICE_ROLE_KEY")
        app.extensions["supabase_issue"] = f"missing_env: {', '.join(missing)}"
        app.logger.warning(
            "Supabase credentials not configured (%s). Set them in environment variables.",
            ", ".join(missing),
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
