import sqlite3
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Query, Response

from . import __version__
from .errors import ApiError
from .schemas import Attendee, ErrorResponse, Event, EventCreate, EventPage, Health, Rsvp, UserCreate, UserCreated
from .security import current_user, get_db, hash_key, new_api_key

# Descriptions are set explicitly: the default HTTP reason phrases differ between Python versions
E = {401: {"model": ErrorResponse, "description": "Missing or invalid API key"},
     422: {"model": ErrorResponse, "description": "Validation error"},
     429: {"model": ErrorResponse, "description": "Rate limit exceeded"}}
NOT_FOUND = {404: {"model": ErrorResponse, "description": "Not found"}}
CONFLICT = {409: {"model": ErrorResponse, "description": "Conflict"}}
FORBIDDEN = {403: {"model": ErrorResponse, "description": "Not the organizer"}}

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


@v1.post("/events/{event_id}/rsvp", response_model=Rsvp, status_code=201, tags=["rsvp"],
         summary="Join an event (or its waiting list if full)", responses={**E, **NOT_FOUND, **CONFLICT})
def join(event_id: int, user=Depends(current_user), db: sqlite3.Connection = Depends(get_db)):
    db.execute("BEGIN IMMEDIATE")  # lock so two people cannot take the last seat at once
    try:
        event = load_event(db, event_id)
        if datetime.fromisoformat(event["starts_at"]) <= datetime.now(UTC):
            raise ApiError(409, "event_started", "This event has already started")
        if db.execute("SELECT 1 FROM rsvps WHERE event_id = ? AND user_id = ?",
                      (event_id, user["id"])).fetchone():
            raise ApiError(409, "already_registered", "You already have an RSVP for this event")
        status = "going" if event["going_count"] < event["capacity"] else "waitlisted"
        db.execute("INSERT INTO rsvps (event_id, user_id, status, created_at) VALUES (?, ?, ?, ?)",
                   (event_id, user["id"], status, now()))
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise
    position = event["waitlist_count"] + 1 if status == "waitlisted" else None
    return {"event_id": event_id, "user_id": user["id"], "status": status, "waitlist_position": position}


@v1.delete("/events/{event_id}/rsvp", status_code=204, tags=["rsvp"],
           summary="Cancel your RSVP; the first person on the waiting list gets the seat",
           responses={**E, **NOT_FOUND})
def cancel(event_id: int, user=Depends(current_user), db: sqlite3.Connection = Depends(get_db)):
    db.execute("BEGIN IMMEDIATE")
    try:
        load_event(db, event_id)
        row = db.execute("SELECT id, status FROM rsvps WHERE event_id = ? AND user_id = ?",
                         (event_id, user["id"])).fetchone()
        if row is None:
            raise ApiError(404, "rsvp_not_found", "You have no RSVP for this event")
        db.execute("DELETE FROM rsvps WHERE id = ?", (row["id"],))
        if row["status"] == "going":
            first = db.execute("SELECT id FROM rsvps WHERE event_id = ? AND status = 'waitlisted' "
                               "ORDER BY created_at, id LIMIT 1", (event_id,)).fetchone()
            if first:
                db.execute("UPDATE rsvps SET status = 'going' WHERE id = ?", (first["id"],))
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise
    return Response(status_code=204)


@v1.get("/events/{event_id}/attendees", response_model=list[Attendee], tags=["rsvp"],
        summary="List attendees (organizer only)", responses={**E, **NOT_FOUND, **FORBIDDEN})
def attendees(event_id: int, user=Depends(current_user), db: sqlite3.Connection = Depends(get_db)):
    event = load_event(db, event_id)
    if event["organizer_id"] != user["id"]:
        raise ApiError(403, "forbidden", "Only the organizer can see the attendee list")
    rows = db.execute("SELECT r.user_id, u.name, r.status, r.created_at FROM rsvps r "
                      "JOIN users u ON u.id = r.user_id WHERE r.event_id = ? "
                      "ORDER BY r.status, r.created_at, r.id", (event_id,)).fetchall()
    return [dict(r) for r in rows]
