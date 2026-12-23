from unittest.mock import patch


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _seed_doc_chunks(fake_db):
    fake_db.table("documents").insert(
        {"id": "doc-os", "user_id": "user-alice", "title": "Operating Systems", "status": "ready"}
    ).execute()
    fake_db.table("document_chunks").insert(
        [
            {
                "id": "ch-1",
                "document_id": "doc-os",
                "user_id": "user-alice",
                "chunk_index": 0,
                "page_number": 12,
                "content": "A deadlock occurs when processes wait indefinitely for resources held by each other. Coffman conditions include mutual exclusion and circular wait.",
            },
            {
                "id": "ch-2",
                "document_id": "doc-os",
                "user_id": "user-alice",
                "chunk_index": 1,
                "page_number": 25,
                "content": "Virtual memory uses paging and page tables to map virtual addresses to physical frames.",
            },
        ]
    ).execute()


def test_off_topic_question_returns_not_covered_without_citations(client, fake_db):
    _seed_doc_chunks(fake_db)
    conv_res = client.post(
        "/api/v1/assistant/conversations",
        headers=_auth_header("token-alice"),
        json={"document_id": "doc-os"},
    )
    conv_id = conv_res.get_json()["conversation"]["id"]

    res = client.post(
        f"/api/v1/assistant/conversations/{conv_id}/chat",
        headers=_auth_header("token-alice"),
        json={"question": "What is the recipe for chocolate cake?"},
    )
    assert res.status_code == 201
    msg = res.get_json()["assistant_message"]
    assert msg["grounded"] is False
    assert msg["sources"] == []
    assert "do not appear to cover" in msg["content"]


def test_in_scope_question_returns_grounded_answer_and_page_citation(client, fake_db):
    _seed_doc_chunks(fake_db)
    conv_res = client.post(
        "/api/v1/assistant/conversations",
        headers=_auth_header("token-alice"),
        json={"document_id": "doc-os"},
    )
    conv_id = conv_res.get_json()["conversation"]["id"]

    fake_ai = {
        "answer": "A deadlock happens when processes wait indefinitely for each other's resources, involving conditions such as circular wait.",
        "covered": True,
        "cited_sources": [1, 99],  # 99 is out of range and must be ignored
    }
    with patch("app.services.assistant_service.generate_json_completion", return_value=fake_ai):
        res = client.post(
            f"/api/v1/assistant/conversations/{conv_id}/chat",
            headers=_auth_header("token-alice"),
            json={"question": "What are deadlocks and circular wait?"},
        )

    assert res.status_code == 201
    msg = res.get_json()["assistant_message"]
    assert msg["grounded"] is True
    assert len(msg["sources"]) == 1
    assert msg["sources"][0]["page_number"] == 12
    assert msg["sources"][0]["document_title"] == "Operating Systems"


def test_cross_user_conversation_access_blocked(client, fake_db):
    conv_res = client.post(
        "/api/v1/assistant/conversations",
        headers=_auth_header("token-alice"),
        json={"title": "Alice Private Chat"},
    )
    conv_id = conv_res.get_json()["conversation"]["id"]

    res = client.get(
        f"/api/v1/assistant/conversations/{conv_id}/messages",
        headers=_auth_header("token-bob"),
    )
    assert res.status_code == 404
