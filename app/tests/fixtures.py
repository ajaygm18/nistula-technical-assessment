from app.core.constants import QueryType


BASE_PAYLOAD = {
    "source": "whatsapp",
    "guest_name": "Rahul Sharma",
    "message": "Is the villa available from April 20 to 24?",
    "timestamp": "2026-05-05T10:30:00Z",
    "booking_ref": "NIS-2024-0891",
    "property_id": "villa-b1",
}


SAMPLE_MESSAGES = {
    QueryType.PRE_SALES_AVAILABILITY: "Is the villa available from April 20 to 24?",
    QueryType.PRE_SALES_PRICING: "What is the rate for 2 adults and one extra guest?",
    QueryType.POST_SALES_CHECKIN: "What time can we check in and what is the WiFi password?",
    QueryType.SPECIAL_REQUEST: "Can you arrange airport transfer and a chef for dinner?",
    QueryType.COMPLAINT: "The AC is not working and this is unacceptable.",
    QueryType.GENERAL_ENQUIRY: "Do you allow parking and does the villa have a private pool?",
    QueryType.OUT_OF_SCOPE: "Who won the cricket match yesterday?",
}


def payload_for(query_type: QueryType) -> dict[str, str]:
    payload = BASE_PAYLOAD.copy()
    payload["message"] = SAMPLE_MESSAGES[query_type]
    return payload
