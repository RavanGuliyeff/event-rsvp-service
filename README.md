# Event RSVP Service

A small REST API for publishing events and registering for them. Each event has a capacity. When it is full, new registrations go to a waiting list, and when someone cancels, the first person on the waiting list automatically gets the seat.

**Group:** M636i
**Member:** Ravan Guliyev

## Features

- REST API under `/v1`, described in [`docs/openapi.yaml`](docs/openapi.yaml)
- API key authentication; organizers alone can see their attendee lists
- Capacity limit, waiting list and automatic promotion on cancellation
- Consistent JSON error format and input validation
- Structured JSON logs, `/health` endpoint, rate limiting and request timeouts
- CI pipeline with linting, tests with coverage, dependency scan and Docker build

## API overview

| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | no | Service and database status |
| POST | `/v1/users` | no | Register and receive an API key |
| POST | `/v1/events` | yes | Create an event |
| GET | `/v1/events` | yes | List events (`limit`, `offset`, `upcoming`) |
| GET | `/v1/events/{id}` | yes | Event details with seat counts |
| POST | `/v1/events/{id}/rsvp` | yes | Join the event or its waiting list |
| DELETE | `/v1/events/{id}/rsvp` | yes | Cancel your RSVP |
| GET | `/v1/events/{id}/attendees` | organizer | Attendees and waiting list |

Errors always look like this:

```json
{
  "error": {"code": "event_not_found", "message": "Event 42 does not exist", "details": []},
  "request_id": "2f1c9a..."
}
```

## Run with Docker

```bash
docker compose up --build
```

The API is then available at http://localhost:8000 and the interactive documentation at http://localhost:8000/docs.

Without Compose:

```bash
docker build -t event-rsvp-service .
docker run -p 8000:8000 -v rsvp-data:/data event-rsvp-service
```

## Configuration

All settings come from environment variables. Copy `.env.example` to `.env` to change them (`.env` is ignored by Git).

| Variable | Default | Meaning |
|---|---|---|
| `PORT` | `8000` | Port the server listens on |
| `DATABASE_PATH` | `data/rsvp.db` (`/data/rsvp.db` in Docker) | SQLite database file |
| `LOG_LEVEL` | `INFO` | Log level |
| `RATE_LIMIT_PER_MINUTE` | `60` | Requests per minute per client |
| `REQUEST_TIMEOUT_SECONDS` | `5` | Requests running longer get `504` |

## Run locally without Docker

Requires Python 3.12 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cd src
uvicorn rsvp.main:app --reload --port 8000
```

## Authentication

1. Create a user. The response contains your API key. It is shown only once, so save it.

   ```bash
   curl -X POST http://localhost:8000/v1/users \
        -H "Content-Type: application/json" \
        -d '{"name": "Ravan"}'
   ```

2. Send the key in the `X-API-Key` header with every request:

   ```bash
   curl http://localhost:8000/v1/events -H "X-API-Key: rsvp_..."
   ```

Example flow:

```bash
# create an event with 20 seats
curl -X POST http://localhost:8000/v1/events -H "X-API-Key: $KEY" -H "Content-Type: application/json" \
     -d '{"title": "Python meetup", "starts_at": "2027-02-01T18:00:00+04:00", "capacity": 20}'

# join it
curl -X POST http://localhost:8000/v1/events/1/rsvp -H "X-API-Key: $KEY"
```

## Tests and checks

```bash
ruff check .                                      # linter
pytest                                            # tests with coverage (fails below 85%)
pip-audit -r requirements.txt -r requirements-dev.txt   # dependency scan
python scripts/export_openapi.py                  # update docs/openapi.yaml after API changes
```

## Project structure

```
src/rsvp/        application code
tests/           automated tests
docs/            OpenAPI spec, security notes, SLOs, dependency scan, changelog
scripts/         helper scripts
.github/workflows/ci.yml   CI pipeline
Dockerfile, docker-compose.yml
```

## Workflow

- `main` is protected: every change goes through a pull request and must pass CI.
- Releases are tagged with semantic versions (`v0.1.0`, `v0.2.0`, `v0.3.0`, `v1.0.0`).
- Changes are listed in [`docs/CHANGELOG.md`](docs/CHANGELOG.md).

## Documentation

- [OpenAPI specification](docs/openapi.yaml)
- [Security notes](docs/security-notes.md)
- [Service level objectives](docs/slo.md)
- [Dependency scan](docs/dependency-scan.md)
- [Changelog](docs/CHANGELOG.md)
