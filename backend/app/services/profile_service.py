from datetime import datetime, timezone
from typing import Any

from app.extensions import get_supabase_admin
from app.schemas.profile import ProfileUpdateRequest

PROFILES_TABLE = "profiles"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _default_profile(uid: str, email: str, display_name: str = "") -> dict[str, Any]:
    now = _utc_now_iso()
    fallback_name = display_name.strip() or (email.split("@")[0] if "@" in email else "Student")
    return {
        "user_id": uid,
        "email": email,
        "full_name": fallback_name,
        "institution": "",
        "semester": "",
        "timezone": "UTC",
        "daily_study_minutes": 120,
        "exam_dates": [],
        "created_at": now,
        "updated_at": now,
    }


def _serialize_profile(row: dict[str, Any], email: str) -> dict[str, Any]:
    now = _utc_now_iso()
    return {
        "uid": row["user_id"],
        "email": row.get("email") or email,
        "full_name": row.get("full_name", "Student"),
        "institution": row.get("institution", ""),
        "semester": row.get("semester", ""),
        "timezone": row.get("timezone", "UTC"),
        "daily_study_minutes": int(row.get("daily_study_minutes", 120)),
        "exam_dates": row.get("exam_dates") or [],
        "created_at": row.get("created_at") or now,
        "updated_at": row.get("updated_at") or now,
    }


def get_or_create_profile(uid: str, email: str, display_name: str = "") -> dict[str, Any]:
    """Fetch the signed-in student's profile from Supabase, creating it if missing."""
    supabase = get_supabase_admin()
    res = supabase.table(PROFILES_TABLE).select("*").eq("user_id", uid).limit(1).execute()
    rows = res.data or []
    if rows:
        return _serialize_profile(rows[0], email)

    default_row = _default_profile(uid, email, display_name)
    inserted = supabase.table(PROFILES_TABLE).insert(default_row).execute()
    created_row = (inserted.data or [default_row])[0]
    return _serialize_profile(created_row, email)


def update_profile(
    uid: str,
    email: str,
    payload: ProfileUpdateRequest,
    display_name: str = "",
) -> dict[str, Any]:
    """Update allowed fields on the signed-in student's profile."""
    current = get_or_create_profile(uid, email, display_name)
    updates = payload.model_dump(exclude_none=True, mode="json")
    updates["updated_at"] = _utc_now_iso()

    supabase = get_supabase_admin()
    res = supabase.table(PROFILES_TABLE).update(updates).eq("user_id", uid).execute()
    updated_row = (res.data or [{**current, "user_id": uid, **updates}])[0]
    return _serialize_profile(updated_row, email)
