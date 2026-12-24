# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-24

### Added
- OpenAPI specification in `docs/openapi.yaml`, with a test that fails if it no longer matches the code.
- Security notes, SLO description and dependency scan report.
- Full README with setup, configuration, Docker and authentication instructions.

## [0.3.0] - 2026-12-24

### Added
- Structured JSON logs with request id, method, path, status and duration.
- `X-Request-ID` header on every response.
- Rate limiting per API key (default 60 requests per minute) with `429` and `Retry-After`.
- Request timeout (`504`) and a safe `500` response for unexpected errors.
- Dockerfile (non-root user, health check) and `docker-compose.yml`.

## [0.2.0] - 2026-12-24

### Added
- `POST /v1/events/{id}/rsvp`: join an event, or its waiting list when it is full.
- `DELETE /v1/events/{id}/rsvp`: cancel; the first person on the waiting list gets the seat.
- `GET /v1/events/{id}/attendees`: attendee list, visible only to the organizer.
- Transactions so two users cannot take the last seat at the same time.

## [0.1.0] - 2026-12-24

### Added
- `POST /v1/users` registration that returns an API key (stored as SHA-256 hash).
- `POST /v1/events`, `GET /v1/events` (pagination, `upcoming` filter) and `GET /v1/events/{id}`.
- `GET /health`.
- Consistent error format and input validation.
- CI pipeline: Ruff, pytest with coverage, pip-audit.
