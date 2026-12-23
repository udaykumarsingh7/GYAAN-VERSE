def test_health_endpoint_is_public(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "ok"
    assert data["service"] == "studyai-backend"
    assert "supabase_configured" in data["integrations"]
    assert "groq_configured" in data["integrations"]
