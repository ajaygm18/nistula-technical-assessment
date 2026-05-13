from app.core.constants import Action, QueryType

# using given instructions logic and enums(improved readability and ease of changes).
def route_action(query_type: QueryType, confidence_score: float) -> Action:
    if query_type == QueryType.COMPLAINT:
        return Action.ESCALATE
    if confidence_score > 0.85:
        return Action.AUTO_SEND
    if 0.60 <= confidence_score <= 0.85:
        return Action.AGENT_REVIEW
    return Action.ESCALATE
