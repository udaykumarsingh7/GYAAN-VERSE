import uuid
from datetime import datetime, timedelta, timezone

from flask import current_app

from app.extensions import ApiError, get_supabase_admin


def check_and_record_ai_usage(uid: str, endpoint: str) -> None:
    """Enforce per-user per-minute and per-day AI request limits (NFR-08)."""
    if current_app.config.get("TESTING"):
        return

    supabase = get_supabase_admin()
    now = datetime.now(timezone.utc)
    one_min_ago = (now - timedelta(minutes=1)).isoformat()
    one_day_ago = (now - timedelta(days=1)).isoformat()

    per_min = int(current_app.config.get("AI_RATE_LIMIT_PER_MIN", 20))
    per_day = int(current_app.config.get("AI_RATE_LIMIT_PER_DAY", 200))

    recent_day = (
        supabase.table("ai_usage")
        .select("id, created_at")
        .eq("user_id", uid)
        .gte("created_at", one_day_ago)
        .execute()
    )
    rows = recent_day.data or []
    if len(rows) >= per_day:
        raise ApiError(
            429,
            "RATE_LIMIT_EXCEEDED",
            "Daily AI request limit reached. Please try again tomorrow.",
        )

    recent_min = [r for r in rows if (r.get("created_at") or "") >= one_min_ago]
    if len(recent_min) >= per_min:
        raise ApiError(
            429,
            "RATE_LIMIT_EXCEEDED",
            "Too many AI requests in one minute. Please wait briefly and retry.",
        )

    supabase.table("ai_usage").insert(
        {
            "id": str(uuid.uuid4()),
            "user_id": uid,
            "endpoint": endpoint,
            "created_at": now.isoformat(),
        }
    ).execute()
