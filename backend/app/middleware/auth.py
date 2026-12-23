from functools import wraps
from typing import Callable

from flask import g, request

from app.extensions import ApiError, verify_id_token


def require_auth(fn: Callable) -> Callable:
    """Verify Firebase ID Bearer token and store user identity on flask.g.

    Always take user_id from g.uid (verified token), never from request payloads.
    """

    @wraps(fn)
    def wrapper(*args, **kwargs):
        if request.method == "OPTIONS":
            return "", 204

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise ApiError(
                401,
                "UNAUTHORIZED",
                "Missing or invalid Authorization header. Expected Bearer token.",
            )

        token = auth_header[len("Bearer ") :].strip()
        if not token:
            raise ApiError(401, "UNAUTHORIZED", "Authentication token is empty.")

        try:
            claims = verify_id_token(token)
        except ApiError:
            raise
        except Exception as exc:
            raise ApiError(
                401,
                "INVALID_TOKEN",
                "Your session is invalid or has expired. Please sign in again.",
            ) from exc

        uid = claims.get("uid") or claims.get("sub")
        if not uid or not isinstance(uid, str):
            raise ApiError(401, "INVALID_TOKEN", "Token does not contain a valid user id.")

        g.uid = uid
        g.email = claims.get("email", "")
        g.token_claims = claims
        return fn(*args, **kwargs)

    return wrapper
