import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query

from . import __version__
from .errors import ApiError
from .schemas import ErrorResponse, Event, EventCreate, EventPage, Health, UserCreate, UserCreated
from .security import current_user, get_db, hash_key, new_api_key

E = {401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 429: {"model": ErrorResponse}}
NOT_FOUND = {404: {"model": ErrorResponse}}

v1 = APIRouter(prefix="/v1")
system = APIRouter()


def now() -> str:
    return datetime.now(UTC).isoformat()


EVENT_SQL = """
SELECT e.*,
       (SELECT count(*) FROM rsvps r WHERE r.event_id = e.id AND r.status = 'going') AS going_count,
       (SELECT count(*) FROM rsvps r WHERE r.event_id = e.id AND r.status = 'waitlisted') AS waitlist_count
FROM events e
"""


COUNT_SQL = "SELECT count(*) FROM events e WHERE (? = 0 OR e.starts_at > ?)"
LIST_SQL = """
SELECT e.*,
       (SELECT count(*) FROM rsvps r WHERE r.event_id = e.id AND r.status = 'going') AS going_count,
       (SELECT count(*) FROM rsvps r WHERE r.event_id = e.id AND r.status = 'waitlisted') AS waitlist_count
FROM events e
WHERE (? = 0 OR e.starts_at > ?)
ORDER BY e.starts_at, e.id
LIMIT ? OFFSET ?
"""


def load_event(db: sqlite3.Connection, event_id: int) -> dict:
    row = db.execute(EVENT_SQL + " WHERE e.id = ?", (event_id,)).fetchone()
    if row is None:
        raise ApiError(404, "event_not_found", f"Event {event_id} does not exist")
    return dict(row)


@system.get("/health", response_model=Health, tags=["system"], summary="Health check")
def health(db: sqlite3.Connection = Depends(get_db)):
    db.execute("SELECT 1")
    return {"status": "ok", "version": __version__, "database": "ok"}


@v1.post("/users", response_model=UserCreated, status_code=201, tags=["users"],
         summary="Register and receive an API key", responses={422: E[422], 429: E[429]})
def create_user(body: UserCreate, db: sqlite3.Connection = Depends(get_db)):
    key = new_api_key()
    cur = db.execute("INSERT INTO users (name, api_key_hash, created_at) VALUES (?, ?, ?)",
                     (body.name, hash_key(key), now()))
    return {"id": cur.lastrowid, "name": body.name, "api_key": key}


@v1.post("/events", response_model=Event, status_code=201, tags=["events"],
         summary="Create an event", responses=E)
def create_event(body: EventCreate, user=Depends(current_user), db: sqlite3.Connection = Depends(get_db)):
    if body.starts_at <= datetime.now(UTC):
        raise ApiError(422, "validation_error", "starts_at must be in the future")
    cur = db.execute(
        "INSERT INTO events (organizer_id, title, description, starts_at, capacity, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (user["id"], body.title, body.description, body.starts_at.astimezone(UTC).isoformat(), body.capacity, now()))
    return load_event(db, cur.lastrowid)


@v1.get("/events", response_model=EventPage, tags=["events"], summary="List events", responses=E)
def list_events(limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0),
                upcoming: bool = Query(False, description="Only events that have not started"),
                user=Depends(current_user), db: sqlite3.Connection = Depends(get_db)):
    args = [int(upcoming), now()]
    total = db.execute(COUNT_SQL, args).fetchone()[0]
    rows = db.execute(LIST_SQL, [*args, limit, offset]).fetchall()
    return {"items": [dict(r) for r in rows], "total": total, "limit": limit, "offset": offset}


@v1.get("/events/{event_id}", response_model=Event, tags=["events"], summary="Get one event",
        responses={**E, **NOT_FOUND})
def get_event(event_id: int, user=Depends(current_user), db: sqlite3.Connection = Depends(get_db)):
    return load_event(db, event_id)
