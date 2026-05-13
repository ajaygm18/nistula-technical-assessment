import logging

from anthropic import Anthropic

from app.config import Settings
from app.core.constants import (
    CLASSIFICATION_PROMPT_TEMPLATE,
    CLASSIFICATION_SYSTEM_PROMPT,
    DRAFT_SYSTEM_PROMPT,
    QueryType,
)
from app.core.errors import ClaudeServiceError
# added logger to log events and claude errors for debugging.     
logger = logging.getLogger(__name__)

# using claude for classification which is more reliable than limited rule based.
CLASSIFICATION_TOOL = {
    "name": "classify_guest_message",
    "description": "Classify a Nistula guest message into exactly one supported query type.",
    "input_schema": {
        "type": "object",
        "properties": {
            "query_type": {
                "type": "string",
                "enum": [query_type.value for query_type in QueryType],
            },
            "reason": {
                "type": "string",
                "description": "Short reason for the selected query type.",
            },
        },
        "required": ["query_type"],
    },
}


class ClaudeClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: Anthropic | None = None

    def _get_client(self) -> Anthropic:
        if self._client is not None:
            return self._client
        if not self.settings.anthropic_api_key:
            logger.warning("Claude request skipped because ANTHROPIC_API_KEY is missing")
            raise ClaudeServiceError("Claude API key is not configured")
        self._client = Anthropic(api_key=self.settings.anthropic_api_key)
        return self._client

    def draft_reply(self, prompt: str) -> str:
        try:
            client = self._get_client()
            response = client.messages.create(
                model=self.settings.anthropic_model,
                max_tokens=300,
                temperature=0.2,
                system=DRAFT_SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as exc:
            logger.exception("Claude API request failed")
            raise ClaudeServiceError("Claude draft failed") from exc

        text_blocks = [
            block.text.strip()
            for block in response.content
            if getattr(block, "type", None) == "text" and getattr(block, "text", None)
        ]
        drafted_reply = "\n".join(text_blocks).strip()
        if not drafted_reply:
            logger.error("Claude API returned no text content")
            raise ClaudeServiceError("Claude returned an empty draft")
        return drafted_reply

# Problem
# When i was using a keyword classification function it was only able to pick up few cases
# the messages from customers cannot be cannot be assumed to use only certain keywords
# It failed on messages like "why is my light flickering"

#Solution
# This was the difficult part where I had to decide how to handle classification.
# First I was using rule based classification, but it was not reliable as we cannot predict what the customer might say.
# So instead of checking from a fixed list of matching words I used claude to classify.
# The decision doubles the api cost but is reliable as we cannot compromise on classification.
# If I had used rule based then for example "What kind of service is this i am want $ back now" would fail to get classified
# and the user would be more frustrated as the complaint would not be escalated.
    def classify_query_type(self, message_text: str) -> QueryType:
        prompt = CLASSIFICATION_PROMPT_TEMPLATE.format(message_text=message_text)

        try:
            client = self._get_client()
            response = client.messages.create(
                model=self.settings.anthropic_model,
                max_tokens=200,
                temperature=0,
                system=CLASSIFICATION_SYSTEM_PROMPT,
                tools=[CLASSIFICATION_TOOL],
                tool_choice={"type": "tool", "name": "classify_guest_message"},
                messages=[{"role": "user", "content": prompt}],
            )
        except Exception as exc:
            logger.exception("Claude classification request failed")
            raise ClaudeServiceError("Claude classification failed") from exc

        for block in response.content:
            if getattr(block, "type", None) != "tool_use":
                continue
            tool_input = getattr(block, "input", None)
            if not isinstance(tool_input, dict):
                continue
            try:
                return QueryType(tool_input["query_type"])
            except (KeyError, ValueError) as exc:
                raise ClaudeServiceError("Claude returned an invalid query type") from exc

        raise ClaudeServiceError("Claude returned no classification tool call")
