import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from app.extensions import ApiError, get_supabase_admin
from app.schemas.planner import CreateTaskRequest, UpdateTaskRequest
from app.services.recommendation_service import get_recommendation_engine


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _get_owned_task(uid: str, task_id: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("study_tasks")
        .select("*")
        .eq("id", task_id)
        .eq("user_id", uid)
        .limit(1)
        .execute()
    )
    rows = res.data or []
    if not rows:
        raise ApiError(404, "TASK_NOT_FOUND", "Study task not found.")
    return rows[0]


def list_tasks(uid: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    res = (
        supabase.table("study_tasks")
        .select("*")
        .eq("user_id", uid)
        .order("task_date", desc=False)
        .execute()
    )
    tasks = res.data or []
    total = len(tasks)
    completed = sum(1 for t in tasks if t.get("status") == "completed")
    completion_rate = round((completed / total) * 100) if total > 0 else 0
    return {
        "tasks": tasks,
        "summary": {
            "total": total,
            "completed": completed,
            "pending": total - completed,
            "completion_rate": completion_rate,
        },
    }


def create_task(uid: str, payload: CreateTaskRequest) -> dict[str, Any]:
    supabase = get_supabase_admin()
    row = {
        "id": str(uuid.uuid4()),
        "user_id": uid,
        "title": payload.title,
        "task_date": payload.task_date.isoformat(),
        "start_time": payload.start_time,
        "duration_minutes": payload.duration_minutes,
        "topic": payload.topic,
        "document_id": payload.document_id,
        "priority": payload.priority,
        "task_type": payload.task_type,
        "status": "pending",
        "completed_at": None,
        "created_at": _utc_now_iso(),
    }
    res = supabase.table("study_tasks").insert(row).execute()
    return (res.data or [row])[0]


def update_task(uid: str, task_id: str, payload: UpdateTaskRequest) -> dict[str, Any]:
    current = _get_owned_task(uid, task_id)
    updates = payload.model_dump(exclude_none=True, mode="json")
    if "status" in updates:
        updates["completed_at"] = _utc_now_iso() if updates["status"] == "completed" else None

    supabase = get_supabase_admin()
    res = (
        supabase.table("study_tasks").update(updates).eq("id", task_id).eq("user_id", uid).execute()
    )
    return (res.data or [{**current, **updates}])[0]


def delete_task(uid: str, task_id: str) -> None:
    _get_owned_task(uid, task_id)
    supabase = get_supabase_admin()
    supabase.table("study_tasks").delete().eq("id", task_id).eq("user_id", uid).execute()


def get_recommendations(uid: str) -> dict[str, Any]:
    supabase = get_supabase_admin()
    attempts_res = (
        supabase.table("quiz_attempts")
        .select("*")
        .eq("user_id", uid)
        .eq("status", "submitted")
        .execute()
    )
    engine = get_recommendation_engine()
    return engine.analyze(attempts_res.data or [])


def generate_personalized_schedule(
    uid: str,
    days: int = 7,
    daily_minutes_override: int | None = None,
    start_date: date | None = None,
) -> list[dict[str, Any]]:
    """Generate daily/weekly study tasks weighted by weak topics and exam dates (FR-08)."""
    supabase = get_supabase_admin()

    profile_res = supabase.table("profiles").select("*").eq("user_id", uid).limit(1).execute()
    profile = (profile_res.data or [{}])[0]
    daily_minutes = daily_minutes_override or int(profile.get("daily_study_minutes", 120))
    exam_dates = profile.get("exam_dates") or []

    docs_res = supabase.table("documents").select("id, title, status").eq("user_id", uid).execute()
    ready_docs = [d for d in (docs_res.data or []) if d.get("status") == "ready"]

    recs = get_recommendations(uid)
    weak_topics = recs.get("weak_topics") or []

    # Build prioritized study queue: (topic_or_subject, priority, document_id)
    queue: list[tuple[str, str, str | None]] = []
    for topic in weak_topics:
        queue.append((topic, "high", None))

    today = start_date or date.today()
    sorted_exams = sorted(
        [e for e in exam_dates if e.get("subject") and e.get("date")],
        key=lambda e: str(e.get("date")),
    )
    for exam in sorted_exams:
        queue.append((exam["subject"], "high", None))

    for doc in ready_docs:
        queue.append((doc["title"], "medium", doc["id"]))

    if not queue:
        queue.append(("General Concept Review", "medium", None))

    task_cycle = [
        ("summary", "Review Summary Notes"),
        ("flashcards", "Practice Flashcards"),
        ("quiz", "Take Practice Quiz"),
        ("revision", "Active Revision"),
    ]

    created_tasks: list[dict[str, Any]] = []
    slot_duration = max(30, min(60, daily_minutes // 2))
    slots_per_day = max(1, min(3, daily_minutes // slot_duration))

    idx = 0
    for day_offset in range(days):
        target_date = (today + timedelta(days=day_offset)).isoformat()
        for slot in range(slots_per_day):
            subject, priority, doc_id = queue[idx % len(queue)]
            task_type, verb = task_cycle[(day_offset + slot) % len(task_cycle)]
            start_hour = 9 + slot * 2
            created_tasks.append(
                {
                    "id": str(uuid.uuid4()),
                    "user_id": uid,
                    "title": f"{verb}: {subject}",
                    "task_date": target_date,
                    "start_time": f"{start_hour:02d}:00",
                    "duration_minutes": slot_duration,
                    "topic": subject[:100],
                    "document_id": doc_id,
                    "priority": priority,
                    "task_type": task_type,
                    "status": "pending",
                    "completed_at": None,
                    "created_at": _utc_now_iso(),
                }
            )
            idx += 1

    if created_tasks:
        supabase.table("study_tasks").insert(created_tasks).execute()

    return created_tasks
