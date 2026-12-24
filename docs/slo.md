# Service Level Objectives

Both objectives are measured over a rolling 30-day window from the structured access logs (`status` and `duration_ms` fields).

## SLO 1: Availability, 99.5%

At least 99.5% of requests return a response that is not a server error (any status except 5xx).

Why this target: the service is used to register for events, so short outages are annoying but not dangerous, and users can simply try again. 99.5% allows about 3.6 hours of errors per month, which is realistic for a single instance with SQLite and no on-call team. A higher target such as 99.9% would require several instances and a shared database.

## SLO 2: Latency, 95% of requests under 300 ms

At least 95% of requests to `/v1/*` complete in less than 300 ms, measured inside the service.

Why this target: all operations are small database reads and writes. In local tests they take a few milliseconds, so 300 ms leaves room for slow disks and busy hours, while still feeling instant to a user. We use the 95th percentile instead of the average because a few slow requests would hide inside an average.

## How the service helps reach these targets

- `GET /health` checks the database and is used by the Docker health check.
- Requests that take longer than `REQUEST_TIMEOUT_SECONDS` (default 5 s) are stopped with `504`, so a slow request cannot block a worker forever.
- Rate limiting (`RATE_LIMIT_PER_MINUTE`) protects the service from one client using all capacity.
- Unhandled errors are caught and logged, and the process keeps running.
