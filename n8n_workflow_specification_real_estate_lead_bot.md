# n8n Workflow Specification — Real Estate Lead Bot

> **Architecture alignment:** This is a workflow proposal, not an implemented workflow contract. The `n8n/workflows/` directory currently contains no workflow JSON. Older direct-MySQL nodes, n8n lead scoring, sample webhook paths, payloads, and response contracts in this draft are superseded and must not be implemented as written. MySQL is accessed only through FastAPI. No Gemini model or credential is confirmed.

## 1. Document Overview

**Project:** PrimeHomes Realty — Real Estate Lead Bot  
**Component:** n8n Automation Workflow  
**Version:** 1.0  
**Purpose:** Propose orchestration for website-chat lead processing, scheduled follow-up, and error handling/human handoff while FastAPI retains business rules and database ownership.

## 2. Workflow Objective

n8n is the approved workflow-orchestration layer between FastAPI, Gemini, and future external integrations. It is not a database client or source of authoritative business state.

The workflow should:

1. Receive a message-processing event from FastAPI after an inbound message has been stored. Dispatch and event contract are not implemented; webhook path selection is pending.
2. Retrieve supported lead and conversation context through FastAPI.
3. Use Gemini to interpret the message and extract candidate fields.
4. Submit supported candidate fields to FastAPI for validation, persistence, and authoritative scoring.
5. Generate and persist a customer response through supported FastAPI message APIs; website delivery remains undecided.
6. Orchestrate notifications, scheduled follow-up, errors, and human escalation only after their API/authentication requirements are resolved.

## 3. High-Level Architecture

```text
React website chat (not implemented)
   ↓
FastAPI stores message → MySQL (five approved tables)
   ┆
   └··· future event/API dispatch (contract and path pending) ···→ n8n
                                                                   ↓
                                                              Gemini (n8n Credential)
                                                                   ↓
                                                   FastAPI APIs for business updates
                                                                   ↓
                                              Response delivery mechanism pending
```

n8n must never connect directly to MySQL. FastAPI owns validation, persistence, lead score, and classification.

## 4. Main n8n Workflow

```text
FastAPI trigger (not implemented; path/contract pending)
   ↓
Validate event and fetch context through FastAPI
   ↓
Gemini extraction (n8n Credentials; model selection pending)
   ↓
Map candidate data to supported lead fields
   ↓
FastAPI validates, persists, and recalculates authoritative score
   ↓
Generate response → persist through message API
   ↓
Notification / error / handoff routing (future)
   ↓
Website delivery mechanism (pending)
```

## 5. Node Specification

### Node 1 — FastAPI Event Trigger (Future)

**Node Type:** Webhook, after an event contract and path are selected.

Automatic backend dispatch does not exist. Do not select or hardcode a webhook path or request fields based on earlier examples in this draft. FastAPI must persist the inbound message before dispatching a future event. The event envelope, authentication, retries, and idempotency are pending design.

### Node 2 — Validate Input

**Node Type:** IF / Code / Set

**Purpose:** Validate the eventually approved event envelope and required identifiers. The exact fields cannot be specified until the event contract is approved.

**Validation Rules:**

- Reject malformed or duplicate events according to the future contract.
- Do not assume the previous `session_id` field; the current API uses UUID-backed lead, conversation, and message records.

### Node 3 — Prepare Lead Data

**Node Type:** Set / Edit Fields

**Purpose:** Retrieve the persisted message and required context using existing FastAPI APIs. No event schema or retrieval credential is currently established. Do not invent a `session_id`, message payload, or backend endpoint.

### Node 4 — AI Lead Analysis

**Node Type:** n8n AI node using Google Gemini Credentials (not configured yet)

**Purpose:** Understand the customer's natural-language message and convert it into structured information.

The AI should identify:

**Customer Information**

```text
name
email
phone
```

**Property Requirements**

```text
property_type
bedrooms
location
budget
```

**Intent**

Interpret the customer's conversational intent. Only the API-supported `transaction_type` values may be submitted to FastAPI:

```text
BUY
RENT
LEASE
```

Any other conversational intent remains interpretation-only unless a future API schema supports it.

**Timeline**

Map extracted timing to values accepted by the current lead schema. The following are examples for internal interpretation only, not an API enum contract.

```text
immediately
within_1_month
within_3_months
researching
unknown
```

**Requirements**

The AI should also identify the customer's specific requirements.

Example:

```text
"3-bedroom apartment around Lekki"
```

### Node 5 — AI Structured Output

The AI must return valid JSON.

**Illustrative internal AI output only; not a FastAPI request schema.**

```json
{
  "customer": {
    "name": null,
    "email": null,
    "phone": null
  },
  "property": {
    "property_type": "apartment",
    "bedrooms": 3,
    "location": "Lekki",
    "budget": 80000000
  },
  "intent": "buying",
  "timeline": "unknown",
  "requirements": [
    "3-bedroom apartment",
    "Lekki"
  ],
  "missing_information": [
    "timeline"
  ]
}
```

The AI must not invent information that the customer did not provide.
The output must be validated and mapped to supported lead fields before FastAPI is called. Do not send `intent`, `requirements`, or AI confidence as though they were current API fields.

Unknown information should be returned as:

```text
null
```

or:

```text
unknown
```

### Node 6 — Parse AI Output

**Node Type:** Structured Output Parser / Code

**Purpose:** Validate and map the AI response to only supported FastAPI lead fields.

Candidate values to map when supported:

```text
customer_name
customer_email
customer_phone

property_type
bedrooms
location
budget

timeline
```

Intent classification, requirements, and missing-information hints may be used for response generation only. They are not existing lead API fields.

### Node 7 — Lead Qualification

**Node Type:** Code / Set

**Purpose:** Identify missing information for a clarification question only. This node must not set an authoritative qualification state, score, or classification.

A lead becomes more complete when it contains:

- Contact information
- Property type
- Location
- Budget
- Timeline
- Clear buying/renting intent

Example:

```text
Name ✓
Phone ✓
Property type ✓
Location ✓
Budget ✓
Timeline ✓
Intent ✓
```

### Node 8 — FastAPI Score and Classification

There is no n8n scoring code. FastAPI calculates and persists the authoritative score when a lead is created or relevant fields change. n8n may read and route on the returned classification: HOT 80–100, WARM 60–79, COLD 0–59.

### Node 9 — FastAPI API Calls (No MySQL Node)

**Node Type:** HTTP Request

n8n must use supported FastAPI operations, for example `PATCH /api/v1/leads/{lead_id}` and `POST /api/v1/conversations/{conversation_id}/messages`. Exact payloads must follow the API Specification. No direct SQL/MySQL connection, credentials, or invented fields such as `session_id`, `requirements`, or `lead_temperature` are allowed. Service authentication remains a prerequisite and is not implemented.

### Node 10 — Generate Customer Response

**Node Type:** AI

**Purpose:** Generate a helpful response based on the information extracted from the customer.

The response should:

- Be conversational
- Be professional
- Avoid pretending to know property availability unless a supported FastAPI operation confirms it
- Ask for missing information
- Guide the customer toward the next step
- Avoid asking for information the customer already provided

**Example customer message:**

```text
Hi, I'm looking for a 3-bedroom apartment around Lekki. My budget is around ₦80 million.
```

**Example response:**

```text
Thanks for reaching out to PrimeHomes Realty. I understand you're looking for a 3-bedroom apartment around Lekki with a budget of about ₦80 million.

I'd be happy to help you narrow down suitable properties. When are you looking to purchase — immediately, within the next month, or later?
```

### Node 11 — Check Lead Priority

**Node Type:** IF / Switch

Check:

```text
classification
```

Notifications are a future integration; no channel is configured or implemented. Use the classification returned by FastAPI rather than recomputing it.

**HOT / WARM / COLD:** Route only after supported FastAPI persistence and the sales-notification policy are approved.

### Node 12 — Sales Notification

**Node Type:** External notification integration (future; channel pending)

**Purpose:** Notify the sales team when a qualified lead requires attention.

**Example HOT lead notification:**

```text
🔥 NEW HOT LEAD

Name: Amina Yusuf
Phone: 08012345678

Property: 3-bedroom apartment
Location: Lekki
Budget: ₦80,000,000

Intent: Buying
Timeline: Within 1 month

FastAPI score: returned score
Classification: HOT

Action:
Contact the lead as soon as possible.
```

### Node 13 — Persist and Deliver Customer Response (Pending)

The workflow may save an outbound message through the existing conversation-message API after service authentication is designed. The backend does not currently return a generated response synchronously, trigger n8n, or expose a confirmed website delivery mechanism. Do not define a callback path or response payload until that mechanism is selected.

## 6. Complete Main Workflow

```text
React website chat
→ FastAPI stores inbound message in MySQL
→ Future FastAPI-to-n8n dispatch (path, contract, and auth pending)
→ n8n retrieves context through FastAPI
→ Gemini extracts candidate fields
→ FastAPI validates, persists, and calculates score/classification
→ n8n generates response and saves outbound message through FastAPI
→ Website response delivery mechanism (pending)
```

## 7. Follow-Up Workflow

The project should have a separate workflow for follow-up.

**Trigger:**

```text
Schedule Trigger
```

The schedule cadence is a pending business/operations decision.

**Workflow:**

```text
Schedule Trigger
      ↓
Retrieve due follow-ups through FastAPI (global endpoint missing)
      ↓
Check reminder idempotency/delivery status (not implemented)
      ↓
Generate reminder (after policy approval)
      ↓
Deliver through an approved channel (not selected)
      ↓
Record reminder delivery (tracking API/schema missing)
```

The existing API lists follow-ups only for a specific lead and supports individual follow-up CRUD/complete/cancel operations. It cannot retrieve all due items for a scheduled workflow. No reminder delivery tracking or idempotency exists. The workflow is blocked on a global due-follow-up API and reminder-delivery contract; do not query MySQL directly.

## 8. Lead Conversation History

Conversation history already exists in the `conversations` and `messages` tables. n8n should retrieve it through FastAPI's conversation and message GET endpoints. The current model uses UUID-backed lead/conversation/message records and `sender_type`/`direction`; it does not use a `session_id` column.

## 9. Error Handling

The future workflow should handle failures gracefully.

Possible errors:

```text
Invalid request
AI failure
Invalid AI JSON
FastAPI/API failure
Notification failure
Timeout
Missing required field
```

**Error handling flow:**

```text
Main Workflow
      │
      ▼
Process Request
      │
      ├── Success → Continue
      │
      └── Error → Error Handler
                       │
                       ├── Log Error
                       ├── Record failure safely
                       └── Route to approved human support (future)
```

Retry policy, delivery confirmation, and a human-routing API are not implemented.

The customer should never receive technical error messages such as:

```text
500 Internal Server Error
JSON parsing failed
Database connection refused
```

Once a response-delivery mechanism exists, use a safe customer-facing fallback such as:

```text
Sorry, I'm having trouble processing your request right now. Please try again in a moment.
```

## 10. Security Requirements

The workflow should:

- Validate incoming requests.
- Avoid exposing API keys.
- Store credentials in n8n Credentials.
- Avoid putting secrets directly inside Code nodes.
- Validate AI output.
- Sanitize user input where appropriate.
- Select and protect a future webhook only after its path and service-auth mechanism are approved.
- Use HTTPS when deployed publicly.
- Do not configure MySQL credentials in n8n; n8n must access records through FastAPI only.
- Do not assume service-to-service authentication already exists.

## 11. Credentials and Integration Configuration

Sensitive configuration must be stored outside workflow logic:

- Google Gemini credential: configure through n8n Credentials when implemented.
- Gemini model: selection pending; no model or API key is confirmed.
- FastAPI service credential: authentication design pending.
- Webhook path and URL: selection pending; do not hardcode a proposal.

**Never commit secrets to GitHub.**

## 12. Testing Requirements

### Test 1 — Complete Buying Lead

```text
Hi, I'm looking for a 3-bedroom apartment in Lekki. My budget is ₦80 million and I want to buy within the next month. My phone number is 08012345678.
```

**Expected:**

```text
Intent: buying
Property: apartment
Bedrooms: 3
Location: Lekki
Budget: ₦80m
Timeline: within_1_month
Classification: HOT
```

### Test 2 — Property Enquiry

```text
Do you have any 2-bedroom apartments in Ikeja?
```

**Expected:**

```text
Intent: property_enquiry
Property: apartment
Bedrooms: 2
Location: Ikeja
Budget: unknown
Timeline: unknown
```

The bot should ask for missing information.

### Test 3 — Land

```text
I need land around Ibadan, preferably below ₦20 million.
```

**Expected:**

```text
Intent: land
Property: land
Location: Ibadan
Budget: ₦20m
```

### Test 4 — General Enquiry

```text
Hello, I want to buy a house.
```

**Expected:**

```text
Intent: buying
Property: house
Location: unknown
Budget: unknown
Timeline: unknown
```

The bot should ask useful follow-up questions.

## 13. Target Acceptance Criteria (Not Yet Met)

The target system should eventually process website messages through FastAPI and n8n, use Gemini for extraction and response generation, rely on FastAPI for score/classification and persistence, deliver responses to the website, notify sales through an approved channel, retrieve due follow-ups safely, and support observable retries and human escalation.

These are not current capabilities. Backend event dispatch, service authentication, response delivery, due-follow-up retrieval, reminder idempotency/tracking, notification delivery, and handoff/assignment are missing.

## 14. Future Integrations

The workflow can later be extended to support:

- WhatsApp Business API
- Telegram
- Email
- Instagram
- Facebook Messenger
- Google Sheets
- CRM systems
- Calendar scheduling
- Property inventory database
- Google Maps
- Sales dashboards
- Analytics
- Automated property recommendations

## 15. Recommended Development Order

1. Approve a FastAPI-to-n8n event trigger path, event payload, service authentication, delivery/retry semantics, and idempotency.
2. Implement backend dispatch only after the contract is agreed; then create the intake workflow.
3. Configure Google Gemini through n8n Credentials and select a model through evaluation; do not assume an API key is configured.
4. Map extracted fields to current lead schemas and let FastAPI validate, persist, and recalculate scores.
5. Decide how the website receives asynchronous bot responses; implement the matching FastAPI delivery mechanism.
6. Approve notification channel and human escalation/assignment behavior.
7. Add a global due-follow-up API plus reminder delivery tracking/idempotency before enabling scheduled follow-ups.

## 16. Target n8n Workflows

### Workflow 1 — AI Lead Intake, Analysis, Qualification, Customer Response, and Sales Notification

```text
FastAPI trigger (path/contract/auth pending)
→ Retrieve context through FastAPI
→ Gemini extraction (n8n Credential)
→ Map supported lead fields
→ FastAPI validation, persistence, authoritative score
→ Generate response
→ Save outbound message through FastAPI
→ Notification (channel pending)
→ Website delivery (mechanism pending)
```

### Workflow 2 — Scheduled Lead Follow-Up

```text
Schedule Trigger
→ Global due-follow-up FastAPI API (missing)
→ Idempotency/delivery check (missing)
→ Generate reminder
→ Deliver through approved channel (pending)
→ Record delivery through supported API (missing)
```

### Workflow 3 — Error Handling and Human Handoff

```text
n8n error trigger
→ Safely record workflow failure and correlation identifiers
→ Retry only under an approved idempotency policy
→ Route to a human using an approved notification/assignment mechanism
```

This workflow depends on service authentication, error/retry semantics, and human handoff/assignment APIs that do not currently exist.

## 17. Project Principle

> **Use n8n for orchestration and integrations, Google Gemini for language understanding and generation, FastAPI for application logic and API control, MySQL for persistent data through FastAPI, and React for customer interaction.**

This separation makes the Real Estate Lead Bot easier to build, test, maintain, and expand.
