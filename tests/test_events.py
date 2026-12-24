from conftest import future


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_register_returns_key_once(client):
    r = client.post("/v1/users", json={"name": "Alice"})
    assert r.status_code == 201
    assert r.json()["api_key"].startswith("rsvp_")


def test_create_and_get_event(client, make_user, make_event):
    h, uid = make_user()
    e = make_event(h, capacity=10, description="Talks and pizza")
    assert e["organizer_id"] == uid and e["going_count"] == 0
    r = client.get(f"/v1/events/{e['id']}", headers=h)
    assert r.status_code == 200 and r.json()["title"] == "Python meetup"


def test_list_events_with_pagination(client, make_user, make_event):
    h, _ = make_user()
    for _ in range(3):
        make_event(h)
    r = client.get("/v1/events?limit=2&offset=0", headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 3 and len(body["items"]) == 2
    assert len(client.get("/v1/events?limit=2&offset=2&upcoming=true", headers=h).json()["items"]) == 1


def test_event_in_the_past_is_rejected(client, make_user):
    h, _ = make_user()
    r = client.post("/v1/events", headers=h,
                    json={"title": "Old", "starts_at": "2020-01-01T10:00:00Z", "capacity": 5})
    assert r.status_code == 422 and r.json()["error"]["code"] == "validation_error"


def test_missing_event_returns_404(client, make_user):
    h, _ = make_user()
    r = client.get("/v1/events/999", headers=h)
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "event_not_found"


def test_timezone_is_required(client, make_user):
    h, _ = make_user()
    r = client.post("/v1/events", headers=h,
                    json={"title": "No tz", "starts_at": "2030-01-01T10:00:00", "capacity": 5})
    assert r.status_code == 422


def test_starts_at_is_stored_in_utc(client, make_user, make_event):
    h, _ = make_user()
    e = make_event(h, starts_at="2030-06-01T12:00:00+04:00")
    assert e["starts_at"].startswith("2030-06-01T08:00:00")


def test_upcoming_filter_hides_started_events(client, make_user, make_event, settings):
    import sqlite3
    h, _ = make_user()
    e = make_event(h)
    with sqlite3.connect(settings.database_path) as c:
        c.execute("UPDATE events SET starts_at = '2020-01-01T00:00:00+00:00' WHERE id = ?", (e["id"],))
    assert client.get("/v1/events?upcoming=true", headers=h).json()["total"] == 0
    assert client.get("/v1/events", headers=h).json()["total"] == 1
    assert future()  # helper stays importable
