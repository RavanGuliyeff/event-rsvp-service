import sqlite3


def test_join_until_full_then_waitlist(client, make_user, make_event):
    org, _ = make_user("Org")
    e = make_event(org, capacity=1)
    a, _ = make_user("Ann")
    b, _ = make_user("Bob")
    assert client.post(f"/v1/events/{e['id']}/rsvp", headers=a).json()["status"] == "going"
    r = client.post(f"/v1/events/{e['id']}/rsvp", headers=b).json()
    assert r["status"] == "waitlisted" and r["waitlist_position"] == 1
    ev = client.get(f"/v1/events/{e['id']}", headers=a).json()
    assert ev["going_count"] == 1 and ev["waitlist_count"] == 1


def test_double_rsvp_is_conflict(client, make_user, make_event):
    h, _ = make_user()
    e = make_event(h)
    client.post(f"/v1/events/{e['id']}/rsvp", headers=h)
    r = client.post(f"/v1/events/{e['id']}/rsvp", headers=h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "already_registered"


def test_cancel_promotes_first_waitlisted(client, make_user, make_event):
    org, _ = make_user("Org")
    e = make_event(org, capacity=1)
    a, _ = make_user("Ann")
    b, bid = make_user("Bob")
    c, _ = make_user("Cem")
    for h in (a, b, c):
        client.post(f"/v1/events/{e['id']}/rsvp", headers=h)
    assert client.delete(f"/v1/events/{e['id']}/rsvp", headers=a).status_code == 204
    people = client.get(f"/v1/events/{e['id']}/attendees", headers=org).json()
    going = [p for p in people if p["status"] == "going"]
    assert len(going) == 1 and going[0]["user_id"] == bid


def test_cancel_waitlisted_does_not_change_going(client, make_user, make_event):
    org, _ = make_user("Org")
    e = make_event(org, capacity=1)
    a, _ = make_user("Ann")
    b, _ = make_user("Bob")
    client.post(f"/v1/events/{e['id']}/rsvp", headers=a)
    client.post(f"/v1/events/{e['id']}/rsvp", headers=b)
    client.delete(f"/v1/events/{e['id']}/rsvp", headers=b)
    ev = client.get(f"/v1/events/{e['id']}", headers=a).json()
    assert ev["going_count"] == 1 and ev["waitlist_count"] == 0


def test_cancel_without_rsvp_is_404(client, make_user, make_event):
    h, _ = make_user()
    e = make_event(h)
    r = client.delete(f"/v1/events/{e['id']}/rsvp", headers=h)
    assert r.status_code == 404 and r.json()["error"]["code"] == "rsvp_not_found"


def test_cannot_join_started_event(client, make_user, make_event, settings):
    h, _ = make_user()
    e = make_event(h)
    with sqlite3.connect(settings.database_path) as c:
        c.execute("UPDATE events SET starts_at = '2020-01-01T00:00:00+00:00' WHERE id = ?", (e["id"],))
    r = client.post(f"/v1/events/{e['id']}/rsvp", headers=h)
    assert r.status_code == 409 and r.json()["error"]["code"] == "event_started"


def test_join_missing_event_is_404(client, make_user):
    h, _ = make_user()
    assert client.post("/v1/events/42/rsvp", headers=h).status_code == 404


def test_only_organizer_sees_attendees(client, make_user, make_event):
    org, _ = make_user("Org")
    other, _ = make_user("Other")
    e = make_event(org)
    r = client.get(f"/v1/events/{e['id']}/attendees", headers=other)
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"
    assert client.get(f"/v1/events/{e['id']}/attendees", headers=org).status_code == 200
