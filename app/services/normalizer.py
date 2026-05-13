from datetime import timezone
from uuid import uuid4

from app.core.constants import QueryType
from app.models.webhook import NormalizedMessage, WebhookMessage

# timezone was not being handled before so I had to write a new function to handle it.
# This one broke several times until I made it work by replacing the offset with Z.
# the datetime library expects a very specific format so I adapted it.
# It is done for the UTC as your requirements file showed Z in unified schema.
def _format_timestamp_for_schema(payload: WebhookMessage) -> str:
    timestamp = payload.timestamp
    if timestamp.utcoffset() == timezone.utc.utcoffset(timestamp):
        return timestamp.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    return timestamp.isoformat()


def normalize_message(payload: WebhookMessage, query_type: QueryType) -> NormalizedMessage:
    return NormalizedMessage(
        message_id=uuid4(),
        source=payload.source,
        guest_name=payload.guest_name,
        message_text=payload.message,
        timestamp=_format_timestamp_for_schema(payload),
        booking_ref=payload.booking_ref,
        property_id=payload.property_id,
        query_type=query_type,
    )
