def test_cors_preflight_allows_render_frontend_origin(client):
    res = client.options(
        "/api/v1/dashboard",
        headers={
            "Origin": "https://gyaan-verse-1.onrender.com",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization, Content-Type",
        },
    )
    assert res.status_code == 204
    assert res.headers.get("Access-Control-Allow-Origin") == "https://gyaan-verse-1.onrender.com"
    assert res.headers.get("Access-Control-Allow-Credentials") == "true"

    allow_methods = res.headers.get("Access-Control-Allow-Methods", "")
    for method in ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"):
        assert method in allow_methods

    allow_headers = res.headers.get("Access-Control-Allow-Headers", "").lower()
    assert "authorization" in allow_headers
    assert "content-type" in allow_headers


def test_cors_actual_get_includes_allow_origin(client):
    res = client.get(
        "/api/v1/dashboard",
        headers={
            "Origin": "https://gyaan-verse-1.onrender.com",
            "Authorization": "Bearer token-alice",
        },
    )
    assert res.status_code == 200
    assert res.headers.get("Access-Control-Allow-Origin") == "https://gyaan-verse-1.onrender.com"
    assert res.headers.get("Access-Control-Allow-Credentials") == "true"
