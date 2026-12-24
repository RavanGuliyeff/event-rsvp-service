def test_missing_key_is_401(client):
    r = client.get("/v1/events")
    assert r.status_code == 401
    assert r.json()["error"]["code"] == "unauthorized"
    assert r.headers["WWW-Authenticate"] == "ApiKey"


def test_wrong_key_is_401(client):
    r = client.get("/v1/events", headers={"X-API-Key": "rsvp_wrong"})
    assert r.status_code == 401 and r.json()["error"]["message"] == "Invalid API key"


def test_api_key_is_not_stored_in_plain_text(client, settings):
    import sqlite3
    key = client.post("/v1/users", json={"name": "Alice"}).json()["api_key"]
    with sqlite3.connect(settings.database_path) as c:
        stored = c.execute("SELECT api_key_hash FROM users").fetchone()[0]
    assert key not in stored and len(stored) == 64


def test_validation_error_format(client, make_user):
    h, _ = make_user()
    r = client.post("/v1/events", headers=h, json={"title": "x", "capacity": 0, "unknown": 1})
    body = r.json()
    assert r.status_code == 422
    assert set(body) == {"error", "request_id"}
    fields = {d["field"] for d in body["error"]["details"]}
    assert {"title", "capacity", "starts_at", "unknown"} <= fields


def test_unknown_route_uses_error_format(client):
    r = client.get("/v1/nothing")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"
