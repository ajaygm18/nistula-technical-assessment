import logging

from fastapi import Depends, FastAPI
# used modular approach and wrote each part in different file.
# before i had written the complete code in main.py later changed after confirmed it all works. 

from app.config import Settings, get_settings
from app.core.constants import OUT_OF_SCOPE_REPLY, QueryType
from app.core.errors import ClaudeServiceError
from app.models.response import DraftResponse
from app.models.webhook import NormalizedMessage, WebhookMessage
from app.services.action_router import route_action
from app.services.claude_client import ClaudeClient
from app.services.confidence import score_confidence
from app.services.normalizer import normalize_message
from app.services.prompt_builder import build_prompt

# added time logging.
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="Nistula Technical Assessment")


def get_claude_client(settings: Settings = Depends(get_settings)) -> ClaudeClient:
    return ClaudeClient(settings)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

# Problem
# I think in production when we have a lot of messages coming in some requests may fail


# Solution
# Due to rate limits the app may fail so I have added fallback.
# and separate message for complaint and general messages.
def _fallback_reply(message: NormalizedMessage) -> str:
    if message.query_type == QueryType.COMPLAINT:
        return (
            f"Hi {message.guest_name}, I’m sorry you’re facing this issue. "
            "I’ve escalated this to the Nistula team for urgent review so someone can assist you as soon as possible."
        )
    return (
        f"Hi {message.guest_name}, thank you for your message. "
        "Our team is reviewing this and will get back to you shortly."
    )


def _resolve_query_type(
    payload: WebhookMessage,
    claude_client: ClaudeClient,
) -> QueryType:
    try:
        # Our first API call to claude for classification.
        return claude_client.classify_query_type(payload.message)
    except ClaudeServiceError:
        logger.info("Claude classification fallback used")
        return QueryType.GENERAL_ENQUIRY


@app.post("/webhook/message", response_model=DraftResponse)
def receive_message(
    payload: WebhookMessage,
    claude_client: ClaudeClient = Depends(get_claude_client),
) -> DraftResponse:
    query_type = _resolve_query_type(payload, claude_client)
    normalized = normalize_message(payload, query_type=query_type)
    if normalized.query_type == QueryType.OUT_OF_SCOPE:
        confidence_score = 0.86
        return DraftResponse(
            message_id=normalized.message_id,
            query_type=normalized.query_type,
            drafted_reply=OUT_OF_SCOPE_REPLY,
            confidence_score=confidence_score,
            action=route_action(normalized.query_type, confidence_score),
        )
    prompt = build_prompt(normalized)

    try:
        drafted_reply = claude_client.draft_reply(prompt)
        confidence_score = score_confidence(normalized)
        action = route_action(normalized.query_type, confidence_score)
    # Fallback handling for claude response errors.
    except ClaudeServiceError:
        logger.info("Returning safe fallback draft", extra={"message_id": str(normalized.message_id)})
        drafted_reply = _fallback_reply(normalized)
        confidence_score = 0.45
        action = route_action(normalized.query_type, confidence_score)

    return DraftResponse(
        message_id=normalized.message_id,
        query_type=normalized.query_type,
        drafted_reply=drafted_reply,
        confidence_score=confidence_score,
        action=action,
    )
