def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_profile_requires_bearer_token(client):
    response = client.get("/api/v1/profile")
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_profile_rejects_invalid_token(client):
    response = client.get("/api/v1/profile", headers=_auth_header("bad-token"))
    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "INVALID_TOKEN"


def test_get_profile_creates_default_for_new_user(client):
    response = client.get("/api/v1/profile", headers=_auth_header("token-alice"))
    assert response.status_code == 200
    profile = response.get_json()["profile"]
    assert profile["uid"] == "user-alice"
    assert profile["email"] == "alice@college.edu"
    assert profile["full_name"] == "Alice Sharma"
    assert profile["daily_study_minutes"] == 120
    assert profile["exam_dates"] == []


def test_patch_profile_updates_allowed_fields(client):
    payload = {
        "full_name": "Alice K. Sharma",
        "institution": "ABC Institute of Technology",
        "semester": "6th Semester",
        "timezone": "Asia/Kolkata",
        "daily_study_minutes": 180,
        "exam_dates": [{"subject": "Database Systems", "date": "2027-01-20", "document_ids": []}],
    }
    response = client.patch(
        "/api/v1/profile",
        headers=_auth_header("token-alice"),
        json=payload,
    )
    assert response.status_code == 200
    profile = response.get_json()["profile"]
    assert profile["full_name"] == "Alice K. Sharma"
    assert profile["institution"] == "ABC Institute of Technology"
    assert profile["daily_study_minutes"] == 180
    assert len(profile["exam_dates"]) == 1
    assert profile["exam_dates"][0]["subject"] == "Database Systems"


def test_patch_profile_blocks_uid_tampering(client):
    response = client.patch(
        "/api/v1/profile",
        headers=_auth_header("token-alice"),
        json={"uid": "user-bob", "full_name": "Hijack"},
    )
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_patch_profile_rejects_invalid_study_minutes(client):
    response = client.patch(
        "/api/v1/profile",
        headers=_auth_header("token-alice"),
        json={"daily_study_minutes": 5},
    )
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "VALIDATION_ERROR"


def test_users_cannot_read_or_overwrite_each_other_profile(client):
    client.patch(
        "/api/v1/profile",
        headers=_auth_header("token-alice"),
        json={"full_name": "Alice Private", "institution": "Alice College"},
    )
    client.patch(
        "/api/v1/profile",
        headers=_auth_header("token-bob"),
        json={"full_name": "Bob Private", "institution": "Bob College"},
    )

    alice_resp = client.get("/api/v1/profile", headers=_auth_header("token-alice"))
    bob_resp = client.get("/api/v1/profile", headers=_auth_header("token-bob"))

    assert alice_resp.get_json()["profile"]["full_name"] == "Alice Private"
    assert bob_resp.get_json()["profile"]["full_name"] == "Bob Private"
    assert alice_resp.get_json()["profile"]["uid"] != bob_resp.get_json()["profile"]["uid"]
