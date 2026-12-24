from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class UserCreate(Strict):
    name: str = Field(min_length=2, max_length=60)


class UserCreated(BaseModel):
    id: int
    name: str
    api_key: str = Field(description="Shown only once. Send it in the X-API-Key header.")


class EventCreate(Strict):
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    starts_at: datetime = Field(description="ISO 8601 date and time with time zone")
    capacity: int = Field(ge=1, le=10000)

    @field_validator("starts_at")
    @classmethod
    def must_have_timezone(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("starts_at must include a time zone, for example 2027-01-15T18:00:00Z")
        return v


class Event(BaseModel):
    id: int
    organizer_id: int
    title: str
    description: str
    starts_at: datetime
    capacity: int
    going_count: int
    waitlist_count: int


class EventPage(BaseModel):
    items: list[Event]
    total: int
    limit: int
    offset: int


class Rsvp(BaseModel):
    event_id: int
    user_id: int
    status: Literal["going", "waitlisted"]
    waitlist_position: int | None = None


class Attendee(BaseModel):
    user_id: int
    name: str
    status: Literal["going", "waitlisted"]
    created_at: datetime


class Health(BaseModel):
    status: Literal["ok"]
    version: str
    database: Literal["ok"]


class ErrorDetail(BaseModel):
    field: str
    issue: str


class ErrorInfo(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail]


class ErrorResponse(BaseModel):
    error: ErrorInfo
    request_id: str | None
