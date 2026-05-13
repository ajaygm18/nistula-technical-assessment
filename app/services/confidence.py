import re

from app.core.constants import KNOWN_PROPERTY_ID, QueryType
from app.models.webhook import NormalizedMessage


BASE_SCORES = {
    QueryType.POST_SALES_CHECKIN: 0.84,
    QueryType.PRE_SALES_AVAILABILITY: 0.82,
    QueryType.PRE_SALES_PRICING: 0.80,
    QueryType.GENERAL_ENQUIRY: 0.74,
    QueryType.SPECIAL_REQUEST: 0.70,
    QueryType.COMPLAINT: 0.50,
    QueryType.OUT_OF_SCOPE: 0.86,
}

# using keywords from examples provided in the task descriiption for confidence boosting.

CONCRETE_DETAIL_PATTERN = re.compile(
    r"\b(\d+|april|may|june|july|august|september|october|november|december|jan|feb|mar)\b",
    re.IGNORECASE,
)
KNOWN_FACT_TERMS = ("wifi", "wi-fi", "check-in", "check in", "pool", "chef", "cancellation", "rate")
RISK_TERMS = (
    "refund",
    "emergency",
    "angry",
    "unacceptable",
    "terrible",
)


def _clamp_score(score: float, upper_bound: float = 1.0) -> float:
    return max(0.0, min(upper_bound, score))


def _has_concrete_details(text: str) -> bool:
    return bool(CONCRETE_DETAIL_PATTERN.search(text))


def _has_known_property_fact(text: str) -> bool:
    return any(term in text for term in KNOWN_FACT_TERMS)


def _has_high_severity_language(text: str) -> bool:
    return any(term in text for term in RISK_TERMS)


def score_confidence(message: NormalizedMessage) -> float:
    score = BASE_SCORES[message.query_type]
    text = message.message_text.lower()

    # Problem
    # For complaints that mentioned property_id or booking_ref, score was being boosed.

    # Solution
    # Fixed an important bug here
    # Hence I moved it to separate condition as it comes under utmost priority 
    # where there is no chance of confidence boosting and not esaclating a complaint.

    if message.query_type == QueryType.COMPLAINT:
        if _has_high_severity_language(text):
            score -= 0.20
        score -= 0.25
        return round(_clamp_score(score, upper_bound=0.59), 2)

    # Minimal boosting for identification details.
    if message.property_id == KNOWN_PROPERTY_ID:
        score += 0.05
    if message.booking_ref:
        score += 0.04

    if message.query_type in {QueryType.PRE_SALES_AVAILABILITY, QueryType.PRE_SALES_PRICING} and _has_concrete_details(
        message.message_text
    ):
        score += 0.04
    # boost confidence for known keywords given in instructions example.
    if message.query_type in {
        QueryType.POST_SALES_CHECKIN,
        QueryType.PRE_SALES_PRICING,
        QueryType.GENERAL_ENQUIRY,
    } and _has_known_property_fact(text):
        score += 0.03

    # I reduced confidence for very short messages as they are difficult to classify.
    if len(message.message_text.split()) <= 3:
        score -= 0.10
    if message.property_id != KNOWN_PROPERTY_ID:
        score -= 0.15
    if _has_high_severity_language(text):
        score -= 0.20
    # Problem
    # This was a major problem the system was marking Special request as auto send.

    # Solution
    # Special request should be set as review so I capped its confidence to 0.85 
    upper_bound = 0.85 if message.query_type == QueryType.SPECIAL_REQUEST else 0.95
    return round(_clamp_score(score, upper_bound=upper_bound), 2)
