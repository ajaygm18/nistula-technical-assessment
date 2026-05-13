from app.core.constants import GUEST_REPLY_PROMPT_TEMPLATE, PROPERTY_CONTEXT
from app.models.webhook import NormalizedMessage


def build_prompt(message: NormalizedMessage) -> str:
    return GUEST_REPLY_PROMPT_TEMPLATE.format(
        property_context=PROPERTY_CONTEXT,
        message_id=message.message_id,
        source=message.source,
        guest_name=message.guest_name,
        message_text=message.message_text,
        timestamp=message.timestamp,
        booking_ref=message.booking_ref or "not provided",
        property_id=message.property_id or "not provided",
        query_type=message.query_type,
    )
