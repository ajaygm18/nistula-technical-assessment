import pytest
from fastapi.testclient import TestClient

from app.core.constants import OUT_OF_SCOPE_REPLY, QueryType
from app.core.errors import ClaudeServiceError
from app.main import app, get_claude_client
from app.tests.fixtures import SAMPLE_MESSAGES, payload_for


class FakeClaudeClient:
    def __init__(self, fail_draft: bool = False) -> None:
        self.fail_draft = fail_draft

    def classify_query_type(self, message_text: str) -> QueryType:
        for query_type, sample_text in SAMPLE_MESSAGES.items():
            if message_text == sample_text:
                return query_type
        return QueryType.GENERAL_ENQUIRY

    def draft_reply(self, prompt: str) -> str:
        if self.fail_draft:
            raise ClaudeServiceError("fake Claude failure")
        return "Hi Rahul, this is a mocked Claude draft."


@pytest.fixture
def client() -> TestClient:
    app.dependency_overrides[get_claude_client] = lambda: FakeClaudeClient()
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    "query_type",
    [
        QueryType.PRE_SALES_AVAILABILITY,
        QueryType.PRE_SALES_PRICING,
        QueryType.POST_SALES_CHECKIN,
        QueryType.SPECIAL_REQUEST,
        QueryType.GENERAL_ENQUIRY,
    ],
)
def test_webhook_returns_expected_query_type(client: TestClient, query_type: QueryType) -> None:
    response = client.post("/webhook/message", json=payload_for(query_type))

    body = response.json()
    assert response.status_code == 200
    assert body["query_type"] == query_type.value
    assert body["drafted_reply"] == "Hi Rahul, this is a mocked Claude draft."
    assert 0.0 <= body["confidence_score"] <= 1.0
    assert body["action"] in {"auto_send", "agent_review", "escalate"}


def test_complaint_escalates_with_low_confidence(client: TestClient) -> None:
    response = client.post("/webhook/message", json=payload_for(QueryType.COMPLAINT))

    body = response.json()
    assert response.status_code == 200
    assert body["query_type"] == "complaint"
    assert body["action"] == "escalate"
    assert body["confidence_score"] < 0.60


def test_out_of_scope_returns_fixed_reply(client: TestClient) -> None:
    response = client.post("/webhook/message", json=payload_for(QueryType.OUT_OF_SCOPE))

    body = response.json()
    assert response.status_code == 200
    assert body["query_type"] == "out_of_scope"
    assert body["drafted_reply"] == OUT_OF_SCOPE_REPLY
    assert body["action"] == "auto_send"


def test_invalid_source_returns_422(client: TestClient) -> None:
    payload = payload_for(QueryType.PRE_SALES_AVAILABILITY)
    payload["source"] = "sms"

    response = client.post("/webhook/message", json=payload)

    assert response.status_code == 422


def test_missing_message_returns_422(client: TestClient) -> None:
    payload = payload_for(QueryType.PRE_SALES_AVAILABILITY)
    payload.pop("message")

    response = client.post("/webhook/message", json=payload)

    assert response.status_code == 422


def test_claude_failure_returns_safe_fallback() -> None:
    app.dependency_overrides[get_claude_client] = lambda: FakeClaudeClient(fail_draft=True)
    with TestClient(app) as client:
        response = client.post("/webhook/message", json=payload_for(QueryType.PRE_SALES_AVAILABILITY))
    app.dependency_overrides.clear()

    body = response.json()
    assert response.status_code == 200
    assert body["drafted_reply"] == "Hi Rahul Sharma, thank you for your message. Our team is reviewing this and will get back to you shortly."
    assert body["confidence_score"] == 0.45
    assert body["action"] == "escalate"
