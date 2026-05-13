# Nistula Assessment Task

## Overview

This FastAPI service receives guest messages from supported booking and messaging channels as an api call and exposes an endpoint for that, normalizes all messages from different sources into one internal schema, classifies the query type based on the message context using claude, drafts a reply with Claude, and returns a confidence score with a the appropriate routing action for that message. I made it intentionally small and assessment focused there is no frontend, authentication layer, runtime database dependency. The PostgreSQL design is written separately in schema.sql.

## Architecture

I have broken down the assignment into smaller problems or modules and solved them each in separate files for modular code design.

- FastAPI endpoint: (localhost:8000) exposes health and webhook routes.
- Pydantic validation: validates the inputs like source, timestamp, guest name, and message content and has separate models for both requests and response.
- Normalizer: This module converts the input schema into unified schema specified in the requirement instructions
- Classifier: We are using strict claude structured based output for classifying the type of query using claude.
- Prompt builder: combines property context, normalized message, and safety instructions and makes it into a complete prompt.
- Claude client: Used Anthropic SDK library and handles provider errors safely.
- Confidence scorer: Includes boosting and penalty system to identify known wordings and different scores for each query type for the appropriate action
- Action router: routes confidence scores to the agent action needs to be taken and picks one among auto_send, agent_review or escalate.


## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Environment Variables

- `ANTHROPIC_API_KEY`: required for live Claude calls.
- `ANTHROPIC_MODEL`: optional model override. Defaults to `claude-sonnet-4-20250514`.
- `APP_ENV`: optional environment label. Defaults to `development`.

## Run Locally

```bash
uvicorn app.main:app --reload
```

## Run Tests

```bash
pytest
```

## Sample curl

```bash
curl -X POST http://localhost:8000/webhook/message \
  -H "Content-Type: application/json" \
  -d '{
    "source": "whatsapp",
    "guest_name": "Rahul Sharma",
    "message": "Is the villa available from April 20 to 24? What is the rate for 2 adults?",
    "timestamp": "2026-05-05T10:30:00Z",
    "booking_ref": "NIS-2024-0891",
    "property_id": "villa-b1"
  }'
```

```
  {
    "message_id": "62155e9b-f8ea-4b70-b948-ad8b3df7c240",
    "query_type": "pre_sales_availability",
    "drafted_reply": "Hi Rahul,\n\nThank you for your interest in Villa B1! Yes, the villa is available from April 20-24. \n\nFor 2 adults, the rate would be INR 18,000 per night (our base rate covers up to 4 guests). You'll have the entire 3-bedroom villa with private pool to yourselves.\n\nCheck-in is at 2pm and check-out at 11am. Our caretaker is available from 8am-10pm, and we can arrange a chef on call with advance booking if you'd like.\n\nWould you like me to proceed with the booking or do you have any other questions about the property?\n\nBest regards,\nNistula Hospitality Team",
    "confidence_score": 0.95,
    "action": "auto_send"
  },
```

## Sample Payloads

The `sample_payloads/` folder contains several webhook examples for availability, pricing, check-in, complaints, and special requests. With the local API running, execute:

```bash
python scripts/test_samples.py
```

## Confidence Scoring Logic

Confidence is condition checking + routing and not real model probability, this cannot be trusted to handle production and is for assessment purpose only. Each query type assigned with a base score according to its type.
Complaints are scored separately with no positive boosts it strictly goes directly into escalate mode, this is because booking details or dates helps but should not increase automation confidence. Non complaints receive context boosts for known property ID, booking reference, relevant dates or numbers for availability/pricing, and known property facts such as WiFi, check-in, pool, chef, cancellation, or rate. Scores are ranged from `0.0` to `1.0`, two decimals, all non complaints are capped at 0.95, special requests are capped at 0.85 so logistics stay in agent review and dont go to auto send due to some confidence boosts, and complaints are capped below `0.60` go to direct esacalation.

1. Claude classifies the message type.

2. confidence.py starts with a base score for that type.

3. If it is a complaint:
   keep score low and force escalation.

4. If it is a normal query:
   increase score when useful context exists:
   property_id, booking_ref, dates, numbers, known villa facts.

5. Reduce score for vague messages, unknown property, or risky language.

6. Cap scores:
   complaint < 0.60
   special_request <= 0.85
   normal queries <= 0.95

7. action_router decides:
   > 0.85 = auto_send
   0.60-0.85 = agent_review
   < 0.60 = escalate


Action thresholds as per the given instruction:
- `confidence_score > 0.85`: `auto_send`
- `0.60 <= confidence_score <= 0.85`: `agent_review`
- `confidence_score < 0.60`: `escalate`
- `complaint`: always `escalate`

## Complaint Handling (calming responses)

Complaints always escalate regardless of any score so we dont miss any. Complaint drafts acknowledge frustration, apologize without admitting legal liability, route to the Nistula team or caretaker for next action, and do not promise refunds or fake claims that a problem has already been fixed.

## Query Classification

Query classification uses Claude with a structured tool schema. The schema restricts `query_type` to the supported enum values, which keeps messy guest language flexible while still giving the backend a validated output. Messages unrelated to Nistula, Villa B1, bookings, stays, hospitality, amenities, or property services are classified as `out_of_scope` and receive a fixed safe reply. If Claude classification fails, the service falls back to `general_enquiry` and continues through the normal safe fallback path instead of crashing.

## Part 2 Database Schema

The database design is in `schema.sql`. It defines a PostgreSQL schema for a unified messaging platform with guests, channel identities, properties, reservations, conversations, messages, AI metadata, and message events. The design keeps one guest profile across all channels, stores every inbound and outbound message in one table, links conversations back to reservations, and records AI confidence, query type, draft status, agent edits, auto-send decisions, and audit events.

## Part 3 Thinking Question

The operational thinking answer is in `thinking.md`. It covers the 3am hot water complaint scenario, including the immediate AI reply, why the wording is careful, what the platform should trigger beyond the message, who gets notified, what gets logged, the 30-minute SLA escalation path, and how repeated Villa B1 hot water complaints should become a maintenance pattern instead of isolated support tickets.


## Design Tradeoffs

- Claude is used for query classification because real guest messages can be unpredictable and may not match simple keyword rules but this creates 2 claude requests that double the api costs, there are several proper solutions for this is the most appropriate for the current assignment level and alloted time.
- No database runtime because the brief asks for the SQL schema as a separate submission artifact and not included in fastapi.

## Important Highlights about my choices

- I set temperature to 0.2 for strictness of response
- I used a system prompt and guardrails to prevent the llm from answering out of scope questions and respond with a gentle message to stay in scope.
- Instead of using manual classification i used claude itself to handle the classification which results in 2 llm cals per message
- For confidence scoring i chose complaints to directly go to escalate mode irrespective of scoring.


## What I Would Improve With More Time

- The current design for query classification is making an api call for anthropic llm which is going to add costs when we scale and is unnecessary
- This is a simple problem and we can solve by other ways

1. use a cheaper model from deepseek, openrouter or kimi for this
2. build a fine tuned classifier and train it with lot of available public datasets on hotel queries or use a cheap good quality llm like deepseek v4 or kimi 2.5 to generate the dataset and use it for classification of the messages to the query types, this is a better longterm approach as it is suitable for production use cases.


- Persistent PostgreSQL storage for fast API connecting directly and storing all the information.

- Currently for confidence scoring is also simple logic based that cannot be used in production we can solve this by the following: 

1. finetuned classifier that returns probabilities that is better for production use too as it is going to understand the context instead of just using if conditions based on keyword matching
2. use multiple confidence like 
classification_confidence
reply_confidence
context_confidence
risk_score
automation_score
- each with its own scoring system


- Employee database access to agent for sending the appropriate notification to the right person and their shift dates and timings to notify the person who is actually working and not on leave
- Human review dashboard for better management.
- Alerting  workflows and action taken response capturing.
- Build RAG system and ingest property specific data and give the agent access to it for better knowledge and preventing hallucination
- Proper metrics data to track and log everything to be analysed later for improvement.
