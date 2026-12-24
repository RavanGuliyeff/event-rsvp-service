# Security Notes

Event RSVP Service, version 1.0.0

## Assets

- User API keys
- Event data and the list of people who registered for each event
- Availability of the service

## Main risks and measures

| Risk | What could happen | Measure in this service |
|---|---|---|
| Stolen or leaked API key | Someone acts as another user | Keys are 32 random bytes (`secrets.token_urlsafe`). Only a SHA-256 hash is stored in the database, so a database leak does not reveal usable keys. The key is shown once at registration. |
| Access to other users' data | A user reads the attendee list of an event they do not own | `GET /v1/events/{id}/attendees` checks that the caller is the organizer and returns `403` otherwise. RSVP changes always use the caller's own user id, never an id from the request. |
| Injection | SQL injection through query parameters or body | All SQL uses parameterised queries. No user input is concatenated into SQL. Ruff rule `S608` checks this in the pipeline. |
| Invalid or oversized input | Crashes or very large records | Pydantic validates every request: length limits on text, `capacity` between 1 and 10,000, time zone required, unknown fields rejected (`extra="forbid"`). |
| Brute force and abuse | Guessing keys, flooding the API | Rate limit per API key (or per IP without a key), 60 requests per minute by default, answered with `429` and `Retry-After`. |
| Race condition on the last seat | Two users get the last seat at the same time | RSVP and cancellation run inside `BEGIN IMMEDIATE` transactions, so only one write happens at a time. |
| Secrets in the repository | Keys or passwords published on GitHub | No secrets are needed in the code. Configuration comes from environment variables. `.env` is in `.gitignore`; only `.env.example` with safe values is committed. |
| Information leaks in errors | Stack traces show internal details | Unhandled errors return a generic `500` message. Details go only to the server log, linked by `request_id`. |
| Vulnerable dependencies | A known CVE in a library | Exact versions are pinned and `pip-audit` runs on every push and pull request. The pipeline fails if a vulnerability is found. See `dependency-scan.md`. |
| Container privileges | An attacker gets root inside the container | The image runs as a non-root user (`uid 10001`) and contains only the runtime dependencies. |

## Known limitations

- API keys do not expire and there is no endpoint to rotate them yet.
- Registration is open: anyone can create a user. A real deployment would add e-mail verification or an admin approval step.
- The service must run behind HTTPS (for example a reverse proxy or a cloud load balancer). It does not terminate TLS itself.
- The rate limiter keeps its counters in memory, so it works per instance only.
