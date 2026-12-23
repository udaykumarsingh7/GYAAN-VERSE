def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_analytics_computes_trends_study_time_and_topics(client, fake_db):
    fake_db.table("quiz_attempts").insert(
        [
            {
                "id": "a1",
                "user_id": "user-alice",
                "quiz_id": "q1",
                "quiz_title": "Quiz 1",
                "status": "submitted",
                "percentage": 50.0,
                "duration_seconds": 300,  # 5 min
                "submitted_at": "2026-12-20T10:00:00+00:00",
                "responses": [
                    {"topic": "SQL", "is_correct": False},
                    {"topic": "SQL", "is_correct": False},
                    {"topic": "SQL", "is_correct": True},
                    {"topic": "SQL", "is_correct": False},
                    {"topic": "SQL", "is_correct": False},
                ],
            },
            {
                "id": "a2",
                "user_id": "user-alice",
                "quiz_id": "q2",
                "quiz_title": "Quiz 2",
                "status": "submitted",
                "percentage": 90.0,
                "duration_seconds": 600,  # 10 min
                "submitted_at": "2026-12-22T10:00:00+00:00",
                "responses": [
                    {"topic": "Indexing", "is_correct": True},
                    {"topic": "Indexing", "is_correct": True},
                ],
            },
        ]
    ).execute()

    client.post(
        "/api/v1/analytics/study-session",
        headers=_auth_header("token-alice"),
        json={"module": "summaries", "duration_minutes": 25},
    )

    res = client.get("/api/v1/analytics", headers=_auth_header("token-alice"))
    assert res.status_code == 200
    data = res.get_json()["analytics"]
    assert data["total_quizzes"] == 2
    assert data["average_score"] == 70.0
    assert data["improvement_delta"] == 40.0
    assert data["total_study_minutes"] == 40  # 25 + 5 + 10
    assert data["weak_topics"] == ["SQL"]
    stats = {s["topic"]: s for s in data["topic_stats"]}
    assert stats["Indexing"]["classification"] == "not_enough_data"
