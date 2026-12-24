# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-24

### Added
- `POST /v1/users` registration that returns an API key (stored as SHA-256 hash).
- `POST /v1/events`, `GET /v1/events` (pagination, `upcoming` filter) and `GET /v1/events/{id}`.
- `GET /health`.
- Consistent error format and input validation.
- CI pipeline: Ruff, pytest with coverage, pip-audit.
