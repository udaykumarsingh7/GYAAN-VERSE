from unittest.mock import patch


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_ready_doc(fake_db, doc_id="doc-1", uid="user-alice"):
    fake_db.table("documents").insert(
        {
            "id": doc_id,
            "user_id": uid,
            "title": "Database Normalization",
            "status": "ready",
        }
    ).execute()
    fake_db.table("document_chunks").insert(
        {
            "id": "c1",
            "document_id": doc_id,
            "user_id": uid,
            "chunk_index": 0,
            "page_number": 1,
            "content": "First normal form removes repeating groups. BCNF resolves functional dependencies.",
        }
    ).execute()


def test_generate_summary_and_persist(client, fake_db):
    _seed_ready_doc(fake_db)
    fake_ai = {
        "title": "Normalization Overview",
        "overview": "Covers 1NF through BCNF.",
        "key_concepts": ["1NF", "BCNF"],
        "takeaways": ["Eliminate redundancy"],
    }
    with patch("app.services.summary_service.generate_json_completion", return_value=fake_ai):
        res = client.post(
            "/api/v1/summaries/generate",
            headers=_auth_header("token-alice"),
            json={"document_id": "doc-1", "summary_type": "overview"},
        )

    assert res.status_code == 201
    summary = res.get_json()["summary"]
    assert summary["title"] == "Normalization Overview"
    assert summary["content"]["key_concepts"] == ["1NF", "BCNF"]

    list_res = client.get("/api/v1/summaries", headers=_auth_header("token-alice"))
    assert len(list_res.get_json()["summaries"]) == 1


def test_generate_flashcards_and_toggle_mastery(client, fake_db):
    _seed_ready_doc(fake_db)
    fake_ai = {
        "title": "Normalization Deck",
        "cards": [
            {"question": "What does 1NF require?", "answer": "Atomic values.", "topic": "1NF"},
            {
                "question": "What is BCNF?",
                "answer": "Every determinant is a candidate key.",
                "topic": "BCNF",
            },
        ],
    }
    with patch("app.services.flashcard_service.generate_json_completion", return_value=fake_ai):
        res = client.post(
            "/api/v1/flashcards/generate",
            headers=_auth_header("token-alice"),
            json={"document_id": "doc-1", "count": 5},
        )

    assert res.status_code == 201
    deck = res.get_json()["deck"]
    assert deck["card_count"] == 2
    assert deck["cards"][0]["mastered"] is False

    patch_res = client.patch(
        f"/api/v1/flashcards/{deck['id']}",
        headers=_auth_header("token-alice"),
        json={"card_id": "card-1", "mastered": True},
    )
    assert patch_res.status_code == 200
    assert patch_res.get_json()["deck"]["cards"][0]["mastered"] is True


def test_other_user_cannot_generate_from_alice_document(client, fake_db):
    _seed_ready_doc(fake_db)
    res = client.post(
        "/api/v1/summaries/generate",
        headers=_auth_header("token-bob"),
        json={"document_id": "doc-1", "summary_type": "overview"},
    )
    assert res.status_code == 404
