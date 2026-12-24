from fastapi.testclient import TestClient

from rsvp.config import Settings
from rsvp.main import create_app


def test_rate_limit_returns_429(tmp_path):
    s = Settings(database_path=str(tmp_path / "rl.db"), port=8000, log_level="INFO",
                 rate_limit_per_minute=3, request_timeout_seconds=5)
    c = TestClient(create_app(s))
    codes = [c.get("/v1/events").status_code for _ in range(4)]
    assert codes == [401, 401, 401, 429]
    last = c.get("/v1/events")
    assert last.headers["Retry-After"] and last.json()["error"]["code"] == "rate_limited"
    assert c.get("/health").status_code == 200  # health is never rate limited


def test_request_id_is_echoed(client):
    r = client.get("/health", headers={"X-Request-ID": "abc123"})
    assert r.headers["X-Request-ID"] == "abc123"


def test_unhandled_error_returns_500_json(client, make_user):
    h, _ = make_user()

    client.app.state.connect = lambda: (_ for _ in ()).throw(RuntimeError("db down"))
    r = client.get("/v1/events", headers=h)
    assert r.status_code == 500
    assert r.json()["error"]["code"] == "internal_error"
    assert "db down" not in r.text


def test_slow_request_times_out(tmp_path):
    import time

    s = Settings(database_path=str(tmp_path / "t.db"), port=8000, log_level="INFO",
                 rate_limit_per_minute=100, request_timeout_seconds=0.05)
    app = create_app(s)

    @app.get("/slow")
    async def slow():
        import asyncio
        await asyncio.sleep(1)
        return {}

    r = TestClient(app).get("/slow")
    assert r.status_code == 504 and r.json()["error"]["code"] == "timeout"
    assert time  # keep import used


def test_logs_are_json(client):
    import io
    import json
    import logging
    stream = io.StringIO()
    logging.getLogger("rsvp").handlers[0].setStream(stream)
    client.get("/health")
    entry = json.loads(stream.getvalue().strip().splitlines()[-1])
    assert entry["path"] == "/health" and entry["status"] == 200 and "duration_ms" in entry
