from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.core.constants import QueryType, Source


# First the booking_ref and property_id were compulsory then I made them optional.
# This helps when these 2 fields were not sent.
class WebhookMessage(BaseModel):
    source: Source
    guest_name: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    timestamp: datetime
    booking_ref: str | None = None
    property_id: str | None = None

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_be_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must be timezone-aware")
        return value

    # Strip the name and message to handle formatting issues, earlier i was not covering that case.
    @field_validator("guest_name", "message")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("booking_ref", "property_id")
    @classmethod
    def optional_strings_to_none(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None


# same goes here make the prop and booking ref optional that was not done before.
class NormalizedMessage(BaseModel):
    message_id: UUID
    source: Source
    guest_name: str
    message_text: str
    timestamp: str
    booking_ref: str | None
    property_id: str | None
    query_type: QueryType
