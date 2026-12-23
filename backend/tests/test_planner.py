from app.services.recommendation_service import RuleBasedRecommendationEngine


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_recommendation_engine_weak_topic_rules():
    engine = RuleBasedRecommendationEngine()
    attempts = [
        {
            "status": "submitted",
            "responses": [
                # Deadlocks: 2/5 = 40% -> weak
                {"topic": "Deadlocks", "is_correct": True},
                {"topic": "Deadlocks", "is_correct": False},
                {"topic": "Deadlocks", "is_correct": False},
                {"topic": "Deadlocks", "is_correct": True},
                {"topic": "Deadlocks", "is_correct": False},
                # Paging: 5/5 = 100% -> strong
                {"topic": "Paging", "is_correct": True},
                {"topic": "Paging", "is_correct": True},
                {"topic": "Paging", "is_correct": True},
                {"topic": "Paging", "is_correct": True},
                {"topic": "Paging", "is_correct": True},
                # Threads: 1/3 -> not_enough_data (< 5 questions)
                {"topic": "Threads", "is_correct": False},
                {"topic": "Threads", "is_correct": False},
                {"topic": "Threads", "is_correct": True},
            ],
        }
    ]
    result = engine.analyze(attempts)
    assert result["weak_topics"] == ["Deadlocks"]
    assert result["strong_topics"] == ["Paging"]

    stats_by_topic = {s["topic"]: s for s in result["topic_stats"]}
    assert stats_by_topic["Deadlocks"]["classification"] == "weak"
    assert stats_by_topic["Paging"]["classification"] == "strong"
    assert stats_by_topic["Threads"]["classification"] == "not_enough_data"


def test_planner_crud_and_schedule_generation(client, fake_db):
    # Seed profile with exam date & weak topic attempt
    fake_db.table("profiles").insert(
        {
            "user_id": "user-alice",
            "daily_study_minutes": 120,
            "exam_dates": [{"subject": "Operating Systems", "date": "2027-01-15"}],
        }
    ).execute()

    # Create manual task
    create_res = client.post(
        "/api/v1/planner/tasks",
        headers=_auth_header("token-alice"),
        json={
            "title": "Read Ch 3 Memory",
            "task_date": "2026-12-24",
            "start_time": "18:00",
            "duration_minutes": 45,
            "topic": "Memory",
            "priority": "high",
            "task_type": "read",
        },
    )
    assert create_res.status_code == 201
    task_id = create_res.get_json()["task"]["id"]

    # Mark completed
    patch_res = client.patch(
        f"/api/v1/planner/tasks/{task_id}",
        headers=_auth_header("token-alice"),
        json={"status": "completed"},
    )
    assert patch_res.status_code == 200
    assert patch_res.get_json()["task"]["status"] == "completed"

    # Generate 3-day schedule
    gen_res = client.post(
        "/api/v1/planner/generate",
        headers=_auth_header("token-alice"),
        json={"days": 3, "daily_minutes": 120},
    )
    assert gen_res.status_code == 201
    assert gen_res.get_json()["generated_count"] >= 3

    list_res = client.get("/api/v1/planner/tasks", headers=_auth_header("token-alice"))
    assert list_res.status_code == 200
    assert list_res.get_json()["summary"]["completed"] == 1
