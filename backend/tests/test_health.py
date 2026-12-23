from app.extensions import _normalize_supabase_url


def test_health_endpoint_is_public(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "studyai-backend"
    assert "supabase_configured" in data["integrations"]
    assert "groq_configured" in data["integrations"]


def test_normalize_supabase_url_strips_rest_suffix_and_quotes():
    assert (
        _normalize_supabase_url(' "https://abc.supabase.co/rest/v1/" ')
        == "https://abc.supabase.co"
    )
    assert _normalize_supabase_url("https://abc.supabase.co/") == "https://abc.supabase.co"
