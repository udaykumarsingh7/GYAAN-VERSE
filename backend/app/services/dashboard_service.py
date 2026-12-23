from typing import Any

from app.extensions import get_supabase_admin


def get_dashboard_overview(uid: str) -> dict[str, Any]:
    """Aggregate student dashboard metrics strictly for the authenticated user (FR-02)."""
    supabase = get_supabase_admin()

    docs_res = supabase.table("documents").select("id, status").eq("user_id", uid).execute()
    docs = docs_res.data or []
    total_documents = len(docs)

    attempts_res = (
        supabase.table("quiz_attempts")
        .select("id, percentage, weak_topics, status")
        .eq("user_id", uid)
        .eq("status", "submitted")
        .execute()
    )
    attempts = attempts_res.data or []
    completed_quizzes = len(attempts)

    average_score = (
        round(sum(float(a.get("percentage", 0)) for a in attempts) / completed_quizzes, 1)
        if completed_quizzes > 0
        else None
    )

    weak_topics_set: list[str] = []
    for attempt in attempts:
        for topic in attempt.get("weak_topics") or []:
            if topic not in weak_topics_set:
                weak_topics_set.append(topic)

    tasks_res = (
        supabase.table("study_tasks")
        .select("id, title, task_date, start_time, duration_minutes, topic, status")
        .eq("user_id", uid)
        .order("task_date", desc=False)
        .execute()
    )
    tasks = tasks_res.data or []
    total_tasks = len(tasks)
    completed_tasks = sum(1 for t in tasks if t.get("status") == "completed")
    learning_progress = round((completed_tasks / total_tasks) * 100) if total_tasks > 0 else 0
    upcoming_tasks = [t for t in tasks if t.get("status") == "pending"][:5]

    activity_res = (
        supabase.table("activity_log")
        .select("id, activity_type, title, ref_id, created_at")
        .eq("user_id", uid)
        .order("created_at", desc=True)
        .limit(8)
        .execute()
    )
    recent_activities = activity_res.data or []

    return {
        "total_documents": total_documents,
        "completed_quizzes": completed_quizzes,
        "average_score": average_score,
        "learning_progress": learning_progress,
        "weak_topics": weak_topics_set[:8],
        "recent_activities": recent_activities,
        "upcoming_tasks": upcoming_tasks,
    }
