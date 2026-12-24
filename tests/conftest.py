import os
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
os.environ.setdefault("DATABASE_PATH", ":memory:")

from rsvp.config import Settings  # noqa: E402
from rsvp.main import create_app  # noqa: E402


@pytest.fixture
def settings(tmp_path):
    return Settings(database_path=str(tmp_path / "test.db"), port=8000, log_level="INFO",
                    rate_limit_per_minute=1000, request_timeout_seconds=5)


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings))


@pytest.fixture
def make_user(client):
    def _make(name="Alice"):
        r = client.post("/v1/users", json={"name": name})
        assert r.status_code == 201
        return {"X-API-Key": r.json()["api_key"]}, r.json()["id"]
    return _make


def future(days=7):
    return (datetime.now(UTC) + timedelta(days=days)).isoformat()


@pytest.fixture
def make_event(client):
    def _make(headers, capacity=2, **extra):
        body = {"title": "Python meetup", "starts_at": future(), "capacity": capacity, **extra}
        r = client.post("/v1/events", json=body, headers=headers)
        assert r.status_code == 201, r.text
        return r.json()
    return _make
