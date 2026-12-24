"""Request id, JSON access log, rate limiting and request timeout."""

import asyncio
import json
import logging
import threading
import time
import uuid
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse

from .errors import error_body
from .security import hash_key

logger = logging.getLogger("rsvp")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "time": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created)) + "Z",
            "level": record.levelname,
            "message": record.getMessage(),
        }
        entry.update(getattr(record, "fields", {}))
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def setup_logging(level: str) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    logger.handlers = [handler]
    logger.setLevel(level)
    logger.propagate = False


class RateLimiter:
    """Sliding window: at most `limit` requests per client in 60 seconds."""

    def __init__(self, limit: int):
        self.limit = limit
        self.hits: dict[str, deque] = defaultdict(deque)
        self.lock = threading.Lock()

    def check(self, client: str) -> int | None:
        """Return None if allowed, otherwise the seconds to wait."""
        now = time.monotonic()
        with self.lock:
            q = self.hits[client]
            while q and now - q[0] >= 60:
                q.popleft()
            if len(q) >= self.limit:
                return int(60 - (now - q[0])) + 1
            q.append(now)
            return None


def install(app, settings) -> None:
    limiter = RateLimiter(settings.rate_limit_per_minute)
    app.state.rate_limiter = limiter

    @app.middleware("http")
    async def observe(request: Request, call_next):
        request.state.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
        started = time.perf_counter()
        key = request.headers.get("X-API-Key")
        client = "key:" + hash_key(key)[:16] if key else "ip:" + (request.client.host if request.client else "?")
        status = 500
        try:
            wait = None if request.url.path == "/health" else limiter.check(client)
            if wait is not None:
                status = 429
                response = JSONResponse(
                    error_body(request, "rate_limited", "Too many requests, try again later"),
                    429, headers={"Retry-After": str(wait)})
            else:
                response = await asyncio.wait_for(call_next(request), settings.request_timeout_seconds)
                status = response.status_code
        except TimeoutError:
            status = 504
            response = JSONResponse(error_body(request, "timeout", "The request took too long"), 504)
        except Exception:
            logger.exception("unhandled error", extra={"fields": {"request_id": request.state.request_id}})
            response = JSONResponse(error_body(request, "internal_error", "Something went wrong"), 500)
        response.headers["X-Request-ID"] = request.state.request_id
        logger.info("request", extra={"fields": {
            "request_id": request.state.request_id, "method": request.method, "path": request.url.path,
            "status": status, "duration_ms": round((time.perf_counter() - started) * 1000, 1), "client": client}})
        return response
