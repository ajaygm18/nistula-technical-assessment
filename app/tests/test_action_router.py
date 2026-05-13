from app.core.constants import Action, QueryType
from app.services.action_router import route_action


def test_action_router_thresholds() -> None:
    assert route_action(QueryType.GENERAL_ENQUIRY, 0.86) == Action.AUTO_SEND
    assert route_action(QueryType.GENERAL_ENQUIRY, 0.85) == Action.AGENT_REVIEW
    assert route_action(QueryType.GENERAL_ENQUIRY, 0.60) == Action.AGENT_REVIEW
    assert route_action(QueryType.GENERAL_ENQUIRY, 0.59) == Action.ESCALATE


def test_complaint_always_escalates() -> None:
    assert route_action(QueryType.COMPLAINT, 0.95) == Action.ESCALATE
