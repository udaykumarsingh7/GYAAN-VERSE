from unittest.mock import patch


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_doc(fake_db):
    fake_db.table("documents").insert(
        {"id": "doc-dbms", "user_id": "user-alice", "title": "DBMS Indexing", "status": "ready"}
    ).execute()
    fake_db.table("document_chunks").insert(
        {
            "id": "ch-1",
            "document_id": "doc-dbms",
            "user_id": "user-alice",
            "chunk_index": 0,
            "page_number": 1,
            "content": "B+ trees keep all data pointers in leaf nodes. Hashing supports O(1) equality lookups.",
        }
    ).execute()


def test_quiz_generation_strips_answer_keys_and_grades_submission(client, fake_db):
    _seed_doc(fake_db)
    fake_ai = {
        "title": "DBMS Indexing Quiz",
        "questions": [
            {
                "type": "mcq",
                "question": "Where are data pointers stored in a B+ tree?",
                "options": ["Root only", "Leaf nodes", "Internal nodes", "Header"],
                "correct_index": 1,
                "correct_answer": "Leaf nodes",
                "topic": "B+ Trees",
                "explanation": "B+ trees store all record pointers in leaf nodes.",
            },
            {
                "type": "fill_blank",
                "question": "Static hashing provides _____ equality lookups.",
                "correct_answer": "O(1)",
                "topic": "Hashing",
                "explanation": "Hash functions map keys directly to buckets.",
            },
            {
                "type": "short_answer",
                "question": "Why are B+ trees preferred for range queries?",
                "correct_answer": "Leaf nodes are linked sequentially.",
                "accepted_keywords": ["leaf", "linked"],
                "topic": "B+ Trees",
                "explanation": "Linked leaves allow sequential scans.",
            },
        ],
    }

    with patch("app.services.quiz_service.generate_json_completion", return_value=fake_ai):
        gen_res = client.post(
            "/api/v1/quizzes/generate",
            headers=_auth_header("token-alice"),
            json={
                "document_id": "doc-dbms",
                "difficulty": "medium",
                "question_count": 5,
                "question_types": ["mcq", "fill_blank", "short_answer"],
            },
        )

    assert gen_res.status_code == 201
    quiz = gen_res.get_json()["quiz"]
    # Verify NO correct answers or explanations leak before submission
    for q in quiz["questions"]:
        assert "correct_index" not in q
        assert "correct_answer" not in q
        assert "explanation" not in q

    # Start attempt
    att_res = client.post(
        f"/api/v1/quizzes/{quiz['id']}/attempts",
        headers=_auth_header("token-alice"),
    )
    assert att_res.status_code == 201
    attempt_id = att_res.get_json()["attempt"]["id"]

    # Submit: q-1 correct, q-2 wrong, q-3 correct -> 2/3 = 66.7%, Hashing weak topic (0/1 < 60%)
    sub_res = client.post(
        f"/api/v1/attempts/{attempt_id}/submit",
        headers=_auth_header("token-alice"),
        json={
            "answers": {
                "q-1": 1,
                "q-2": "O(n)",
                "q-3": "Because the leaf nodes are linked together.",
            },
            "duration_seconds": 45,
        },
    )
    assert sub_res.status_code == 200
    result = sub_res.get_json()["attempt"]
    assert result["status"] == "submitted"
    assert result["score"] == 2.0
    assert result["max_score"] == 3.0
    assert result["percentage"] == 66.7
    assert result["weak_topics"] == ["Hashing"]

    # Double-submission must be rejected with 409
    dup_res = client.post(
        f"/api/v1/attempts/{attempt_id}/submit",
        headers=_auth_header("token-alice"),
        json={"answers": {"q-1": 1}},
    )
    assert dup_res.status_code == 409
