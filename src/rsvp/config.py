"""Configuration is read from environment variables only."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_path: str
    port: int
    log_level: str
    rate_limit_per_minute: int
    request_timeout_seconds: float


def get_settings() -> Settings:
    return Settings(
        database_path=os.getenv("DATABASE_PATH", "data/rsvp.db"),
        port=int(os.getenv("PORT", "8000")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        rate_limit_per_minute=int(os.getenv("RATE_LIMIT_PER_MINUTE", "60")),
        request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "5")),
    )
