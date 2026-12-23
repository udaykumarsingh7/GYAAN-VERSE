def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_dashboard_requires_auth(client):
    res = client.get("/api/v1/dashboard")
    assert res.status_code == 401


def test_dashboard_empty_state(client):
    res = client.get("/api/v1/dashboard", headers=_auth_header("token-alice"))
    assert res.status_code == 200
    dash = res.get_json()["dashboard"]
    assert dash["total_documents"] == 0
    assert dash["completed_quizzes"] == 0
    assert dash["average_score"] is None
    assert dash["learning_progress"] == 0
    assert dash["weak_topics"] == []
    assert dash["recent_activities"] == []
    assert dash["upcoming_tasks"] == []


def test_dashboard_aggregates_only_signed_in_user(client, fake_db):
    fake_db.table("documents").insert(
        {"id": "d1", "user_id": "user-alice", "title": "OS Notes", "status": "ready"}
    ).execute()
    fake_db.table("documents").insert(
        {"id": "d2", "user_id": "user-bob", "title": "Bob Notes", "status": "ready"}
    ).execute()

    fake_db.table("quiz_attempts").insert(
        {
            "id": "a1",
            "user_id": "user-alice",
            "quiz_id": "q1",
            "status": "submitted",
            "percentage": 80,
            "weak_topics": ["Deadlocks"],
        }
    ).execute()
    fake_db.table("quiz_attempts").insert(
        {
            "id": "a2",
            "user_id": "user-alice",
            "quiz_id": "q2",
            "status": "submitted",
            "percentage": 60,
            "weak_topics": ["Paging"],
        }
    ).execute()
    fake_db.table("quiz_attempts").insert(
        {
            "id": "a3",
            "user_id": "user-bob",
            "quiz_id": "q3",
            "status": "submitted",
            "percentage": 10,
            "weak_topics": ["BobTopic"],
        }
    ).execute()

    fake_db.table("study_tasks").insert(
        {
            "id": "t1",
            "user_id": "user-alice",
            "title": "Revise Deadlocks",
            "task_date": "2026-12-24",
            "duration_minutes": 45,
            "status": "pending",
        }
    ).execute()
    fake_db.table("study_tasks").insert(
        {
            "id": "t2",
            "user_id": "user-alice",
            "title": "Read Ch 1",
            "task_date": "2026-12-23",
            "duration_minutes": 30,
            "status": "completed",
        }
    ).execute()

    res = client.get("/api/v1/dashboard", headers=_auth_header("token-alice"))
    assert res.status_code == 200
    dash = res.get_json()["dashboard"]
    assert dash["total_documents"] == 1
    assert dash["completed_quizzes"] == 2
    assert dash["average_score"] == 70.0
    assert dash["learning_progress"] == 50
    assert dash["weak_topics"] == ["Deadlocks", "Paging"]
    assert len(dash["upcoming_tasks"]) == 1
    assert dash["upcoming_tasks"][0]["title"] == "Revise Deadlocks"
