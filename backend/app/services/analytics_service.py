import uuid
from datetime import datetime, timezone
from typing import Any

from app.extensions import get_supabase_admin
from app.services.recommendation_service import get_recommendation_engine


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def log_study_session(
    uid: str,
    module: str,
    duration_minutes: int,
    document_id: str | None = None,
) -> dict[str, Any]:
    """Record a tracked study session for analytics (FR-09)."""
    supabase = get_supabase_admin()
    row = {
        "id": str(uuid.uuid4()),
        "user_id": uid,
        "module": module.strip(),
        "duration_minutes": duration_minutes,
        "document_id": document_id,
        "created_at": _utc_now_iso(),
    }
    res = supabase.table("study_sessions").insert(row).execute()
    return (res.data or [row])[0]


def get_learning_analytics(uid: str) -> dict[str, Any]:
    """Compute quiz trends, topic accuracy, study time, and weekly progress (FR-09)."""
    supabase = get_supabase_admin()

    attempts_res = (
        supabase.table("quiz_attempts")
        .select("*")
        .eq("user_id", uid)
        .eq("status", "submitted")
        .order("submitted_at", desc=False)
        .execute()
    )
    attempts = attempts_res.data or []

    sessions_res = supabase.table("study_sessions").select("*").eq("user_id", uid).execute()
    sessions = sessions_res.data or []

    tasks_res = (
        supabase.table("study_tasks")
        .select("id, status, duration_minutes, task_date")
        .eq("user_id", uid)
        .execute()
    )
    tasks = tasks_res.data or []

    total_quizzes = len(attempts)
    average_score = (
        round(sum(float(a.get("percentage", 0)) for a in attempts) / total_quizzes, 1)
        if total_quizzes > 0
        else None
    )

    # Tracked study minutes = logged sessions + quiz durations + completed task durations
    session_mins = sum(int(s.get("duration_minutes", 0)) for s in sessions)
    quiz_mins = round(sum(int(a.get("duration_seconds", 0)) for a in attempts) / 60)
    task_mins = sum(
        int(t.get("duration_minutes", 0)) for t in tasks if t.get("status") == "completed"
    )
    total_study_minutes = session_mins + quiz_mins + task_mins

    # Score trend over time
    score_trend = [
        {
            "label": (a.get("submitted_at") or "")[:10] or f"Quiz {idx + 1}",
            "quiz": a.get("quiz_title", f"Quiz {idx + 1}"),
            "score": float(a.get("percentage", 0)),
        }
        for idx, a in enumerate(attempts)
    ]

    # Improvement trend: compare last half vs first half of attempts
    improvement_delta = None
    if total_quizzes >= 2:
        mid = total_quizzes // 2
        first_avg = sum(float(a.get("percentage", 0)) for a in attempts[:mid]) / mid
        second_avg = sum(float(a.get("percentage", 0)) for a in attempts[mid:]) / (
            total_quizzes - mid
        )
        improvement_delta = round(second_avg - first_avg, 1)

    # Topic analysis & recommendations via rule-based engine
    analysis = get_recommendation_engine().analyze(attempts)

    # Weekly progress buckets (ISO week)
    weekly_map: dict[str, dict[str, Any]] = {}
    for a in attempts:
        dt_str = (a.get("submitted_at") or "")[:10]
        if len(dt_str) == 10:
            try:
                dt = datetime.strptime(dt_str, "%Y-%m-%d")
                week_key = f"{dt.isocalendar().year}-W{dt.isocalendar().week:02d}"
            except ValueError:
                week_key = "Unknown"
        else:
            week_key = "Unknown"
        bucket = weekly_map.setdefault(
            week_key, {"week": week_key, "quizzes": 0, "score_sum": 0.0, "tasks_completed": 0}
        )
        bucket["quizzes"] += 1
        bucket["score_sum"] += float(a.get("percentage", 0))

    for t in tasks:
        if t.get("status") != "completed":
            continue
        dt_str = (t.get("task_date") or "")[:10]
        if len(dt_str) == 10:
            try:
                dt = datetime.strptime(dt_str, "%Y-%m-%d")
                week_key = f"{dt.isocalendar().year}-W{dt.isocalendar().week:02d}"
            except ValueError:
                week_key = "Unknown"
            bucket = weekly_map.setdefault(
                week_key, {"week": week_key, "quizzes": 0, "score_sum": 0.0, "tasks_completed": 0}
            )
            bucket["tasks_completed"] += 1

    weekly_progress = [
        {
            "week": b["week"],
            "quizzes": b["quizzes"],
            "avg_score": round(b["score_sum"] / b["quizzes"], 1) if b["quizzes"] > 0 else 0,
            "tasks_completed": b["tasks_completed"],
        }
        for b in sorted(weekly_map.values(), key=lambda x: x["week"])
    ]

    completed_tasks = sum(1 for t in tasks if t.get("status") == "completed")
    task_completion_rate = round((completed_tasks / len(tasks)) * 100) if tasks else 0

    return {
        "total_study_minutes": total_study_minutes,
        "total_quizzes": total_quizzes,
        "average_score": average_score,
        "improvement_delta": improvement_delta,
        "task_completion_rate": task_completion_rate,
        "score_trend": score_trend,
        "topic_stats": analysis["topic_stats"],
        "weak_topics": analysis["weak_topics"],
        "strong_topics": analysis["strong_topics"],
        "recommendations": analysis["recommendations"],
        "weekly_progress": weekly_progress,
    }
