from uuid import uuid4

from app.core.constants import QueryType, Source
from app.models.webhook import NormalizedMessage
from app.services.confidence import score_confidence


def make_message(query_type: QueryType, text: str = "Test message from April 20") -> NormalizedMessage:
    return NormalizedMessage(
        message_id=uuid4(),
        source=Source.WHATSAPP,
        guest_name="Rahul Sharma",
        message_text=text,
        timestamp="2026-05-05T10:30:00Z",
        booking_ref="NIS-2024-0891",
        property_id="villa-b1",
        query_type=query_type,
    )


def test_confidence_scores_stay_between_zero_and_one() -> None:
    for query_type in QueryType:
        score = score_confidence(make_message(query_type))
        assert 0.0 <= score <= 1.0


def test_complaint_confidence_is_capped_below_review_threshold() -> None:
    score = score_confidence(
        make_message(
            QueryType.COMPLAINT,
            "The AC is not working and this is unacceptable. My booking is NIS-2024-0891.",
        )
    )

    assert score < 0.60


def test_special_request_does_not_auto_send_even_with_context() -> None:
    score = score_confidence(
        make_message(
            QueryType.SPECIAL_REQUEST,
            "Can you arrange airport transfer for April 20 at villa-b1 booking NIS-2024-0891?",
        )
    )

    assert score <= 0.85
