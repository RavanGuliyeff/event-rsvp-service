"""API key authentication. Only a SHA-256 hash of each key is stored."""

import hashlib
import secrets
import sqlite3

from fastapi import Depends, Request
from fastapi.security import APIKeyHeader

from .errors import ApiError

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def new_api_key() -> str:
    return "rsvp_" + secrets.token_urlsafe(32)


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def get_db(request: Request):
    yield from request.app.state.connect()


def current_user(key: str | None = Depends(api_key_header), db: sqlite3.Connection = Depends(get_db)):
    if not key:
        raise ApiError(401, "unauthorized", "Missing X-API-Key header", {"WWW-Authenticate": "ApiKey"})
    row = db.execute("SELECT id, name FROM users WHERE api_key_hash = ?", (hash_key(key),)).fetchone()
    if row is None:
        raise ApiError(401, "unauthorized", "Invalid API key", {"WWW-Authenticate": "ApiKey"})
    return dict(row)
