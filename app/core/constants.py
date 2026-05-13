from enum import StrEnum

# First the strings were hadcoded in the code then i moved all to same file.
# I used enum to store strings for better type safety and easier maintenance.

class Source(StrEnum):
    WHATSAPP = "whatsapp"
    BOOKING_COM = "booking_com"
    AIRBNB = "airbnb"
    INSTAGRAM = "instagram"
    DIRECT = "direct"


class QueryType(StrEnum):
    PRE_SALES_AVAILABILITY = "pre_sales_availability"
    PRE_SALES_PRICING = "pre_sales_pricing"
    POST_SALES_CHECKIN = "post_sales_checkin"
    SPECIAL_REQUEST = "special_request"
    COMPLAINT = "complaint"
    GENERAL_ENQUIRY = "general_enquiry"
    OUT_OF_SCOPE = "out_of_scope"


class Action(StrEnum):
    AUTO_SEND = "auto_send"
    AGENT_REVIEW = "agent_review"
    ESCALATE = "escalate"


PROPERTY_CONTEXT = """Property: Villa B1, Assagao, North Goa
Bedrooms: 3 | Max guests: 6 | Private pool: Yes
Check-in: 2pm | Check-out: 11am
Base rate: INR 18,000 per night up to 4 guests
Extra guest: INR 2,000 per night per person
WiFi password: Nistula@2024
Caretaker: Available 8am to 10pm
Chef on call: Yes, pre-booking required
Availability April 20-24: Available
Cancellation: Free up to 7 days before check-in"""


OUT_OF_SCOPE_REPLY = (
    "Thank you for reaching out. We are here to assist you with any questions or concerns related "
    "to our property and services. Please let us know how we can help you with your stay at Villa B1."
)

# Problem
# Using a user role was not reliable as the human accessing the llm may modify the context
# It is unsafe to rely on user role for guardrails.

#Solution
# Instead of using a user role i used the system role so the llm responses are stricter
# this prevents abuse and does not let anyone use the chat for other purposes.
DRAFT_SYSTEM_PROMPT = """You are drafting a guest reply for Nistula's hospitality operations team.

Role:
- You are a careful hospitality operations assistant.
- You write draft replies only; you never claim the reply has already been sent.
- You prioritize guest safety, operational escalation, and factual accuracy.

Guardrails:
- Draft a warm, concise, helpful hospitality reply.
- Use only the provided property context.
- Do not invent availability, prices, policies, refunds, or staff actions.
- If information is missing, say the team will confirm.
- For complaints, emergencies, refunds, or safety-sensitive issues:
  - acknowledge the guest's frustration
  - apologize without admitting legal liability
  - say the issue has been escalated to the team/caretaker
  - do not promise a refund
  - do not claim the problem is already fixed
- Incase the message from the user is out of scope(not related to our services) respond with "Thank you for reaching out. We are here to assist you with any questions or concerns related to our property and services. Please let us know how we can help you with your stay at Villa B1.".
- Do not claim the reply was sent. It is only a draft.
- Do not include labels, footers, metadata, or notes such as "Draft reply" in the guest-facing text.
- Keep the reply under 120 words unless necessary."""


GUEST_REPLY_PROMPT_TEMPLATE = """Property context:
{property_context}

Normalized guest message:
- message_id: {message_id}
- source: {source}
- guest_name: {guest_name}
- message_text: {message_text}
- timestamp: {timestamp}
- booking_ref: {booking_ref}
- property_id: {property_id}
- query_type: {query_type}

Return only the drafted guest reply text."""


CLASSIFICATION_SYSTEM_PROMPT = """You classify Nistula guest messages into exactly one query_type.

Role:
- You are an intent classifier for hospitality guest operations.
- You must use the provided tool and choose exactly one enum value.
- You do not draft guest replies in this step.

Allowed query_type values:
- pre_sales_availability
- pre_sales_pricing
- post_sales_checkin
- special_request
- complaint
- general_enquiry
- out_of_scope

Rules:
- Use complaint for service failures, maintenance issues, broken amenities, safety-sensitive issues, abuse, anger, or refund requests etc.
- Use post_sales_checkin for check-in, checkout, WiFi, caretaker, address, or access questions etc.
- Use special_request for airport transfer, chef, decor, birthdays, anniversaries, extra beds, or ordered services etc.
- Use pre_sales_availability for availability, booking date, and stay date questions etc.
- Use pre_sales_pricing for rate, price, cost, tariff, and guest charge questions etc.
- Use general_enquiry for property amenity or policy questions that do not fit above. etc
- Use out_of_scope for messages unrelated to Nistula, Villa B1, booking, stays, hospitality, property amenities, or property services.

Note that sometimes the guest message may not be in the list of examples of the query type I have provided but you should be able to think if it is related to that query despite it not being listed in my examples.
"""



CLASSIFICATION_PROMPT_TEMPLATE = """Guest message:
{message_text}"""


KNOWN_PROPERTY_ID = "villa-b1"
DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-4-20250514"
