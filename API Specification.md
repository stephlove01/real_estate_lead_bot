# API Specification

## PrimeHomes Realty — Real Estate Lead Bot

**Document:** API Specification  
**Version:** 1.0  
**Status:** Draft  
**Backend:** Python + FastAPI  
**Frontend:** React  
**Automation:** n8n  
**Database:** MySQL
**API Style:** REST  
**Primary Format:** JSON

---

> **Implementation baseline:** This specification contains both implemented contracts and future integration proposals. Implemented APIs are the lead, conversation/message, follow-up, and authentication/user routes documented below. MySQL contains exactly five application tables: `leads`, `conversations`, `messages`, `follow_ups`, and `users`. Only `/api/v1/auth/me` and `/api/v1/users` currently require user JWT authentication. There is no backend-to-n8n dispatch, selected webhook path, n8n service credential, message-processing status, global due-follow-up API, or response-delivery API. Sections explicitly marked proposed or future are not implemented contracts.

# 1. Purpose

This document defines the API contract for the PrimeHomes Realty Real Estate Lead Bot.

The API is the controlled communication layer between the frontend, backend services, n8n workflows, AI processing, and database.

It defines:

- API endpoints
- HTTP methods
- Request schemas
- Response schemas
- Validation rules
- Authentication
- Authorization
- Error handling
- Pagination
- Filtering
- Webhooks
- Idempotency
- n8n integration
- AI integration boundaries
- API versioning

This document should be treated as the **contract between system components**.

Any developer or AI coding agent implementing an API consumer or provider should follow this specification.

---

# 2. API Architecture

The primary application architecture is:

```text
┌──────────────────┐
│      React       │
│    Frontend      │
└────────┬─────────┘
         │
         │ HTTPS / JSON
         ▼
┌──────────────────┐
│     FastAPI      │
│   REST API       │
└────────┬─────────┘
         │
         ├───────────────┐
         │               │
         ▼               ▼
┌────────────────┐
│     MySQL      │
│ 5 MVP tables   │
└────────────────┘

FastAPI ⇄ n8n is an approved future integration; n8n must use FastAPI APIs and must not connect directly to MySQL.
```

---

# 3. API Design Principle

The API should follow this principle:

> **FastAPI owns application access and business boundaries. n8n owns workflow orchestration.**

This means n8n should not become the application's unrestricted database/API layer.

For example:

```text
React
  ↓
FastAPI
  ↓
Business Logic
  ↓
Database
```

rather than:

```text
React
  ↓
n8n
  ↓
Database
```

n8n can still communicate with FastAPI for automation-specific operations.

---

# 4. API Base URL

Development:

```text
http://localhost:8000
```

Production:

```text
https://api.primehomes.example
```

The production domain is a placeholder and must be replaced with the actual deployment domain.

---

# 5. API Versioning

All public application endpoints should be versioned.

Initial version:

```text
/api/v1
```

Example:

```text
/api/v1/leads
```

Future breaking changes should use:

```text
/api/v2
```

Avoid silently changing the behaviour of an existing API contract.

---

# 6. Content Type

Requests containing JSON should use:

```http
Content-Type: application/json
```

Responses should normally use:

```http
Content-Type: application/json
```

---

# 7. Authentication

The authentication API provides bearer-token protection for
`GET /api/v1/auth/me` and `GET /api/v1/users`. Other endpoints are not made
authenticated by this MVP scope.

The preferred MVP authentication model is:

```text
JWT
```

Conceptual flow:

```text
User
 ↓
POST /auth/login
 ↓
FastAPI
 ↓
JWT Access Token
 ↓
React
 ↓
Authorization Header
```

Example:

```http
Authorization: Bearer <access_token>
```

---

# 8. Authentication Responsibilities

FastAPI is responsible for:

- Validating credentials.
- Generating tokens.
- Validating tokens.
- Identifying users.
- Checking user status.
- Enforcing authorization.

React must never contain:

- Database credentials.
- n8n credentials.
- AI provider API keys.
- Internal service secrets.

---

# 9. Roles

The existing database constrains role values, but this MVP authentication API
does not expose role management or implement role-based permissions.

Initial roles:

```text
ADMIN
MANAGER
SALES_AGENT
```

Authorization should be role-aware.

Example:

```text
ADMIN
 ├── Manage users
 ├── Manage leads
 ├── View reports
 └── Configure system

MANAGER
 ├── View leads
 ├── Assign leads
 ├── Manage follow-ups
 └── View reports

SALES_AGENT
 ├── View assigned leads
 ├── Update leads
 ├── Add notes
 └── Manage follow-ups
```

---

# 10. API Resource Model

The initial API resources are:

```text
/auth
/users
/leads
/conversations
/messages
/scores
/follow-ups
/activities
/integrations
/health
```

Future resources may include:

```text
/properties
/appointments
/notifications
/analytics
```

---

# 11. Health Check

## Endpoint

```http
GET /health
```

Purpose:

Determine whether the API service is running.

### Response

```json
{
  "status": "ok"
}
```

---

# 12. Detailed Health Check

A future internal endpoint may expose dependency health.

```http
GET /health/ready
```

Example:

```json
{
  "status": "ok",
  "database": "ok",
  "n8n": "ok"
}
```

This endpoint should not expose secrets or sensitive infrastructure information.

---

# 13. Authentication and User Endpoints

JWT settings are read from the existing environment configuration:
`JWT_SECRET`, `JWT_ALGORITHM`, and `ACCESS_TOKEN_EXPIRE_MINUTES`. `JWT_SECRET`
must be a non-placeholder value of at least 32 bytes. The example placeholder
is rejected; authentication returns `503 Service Unavailable` until a valid
secret is configured. The default access-token lifetime is 60 minutes.

## Register

```http
POST /api/v1/auth/register
```

Request:

```json
{
  "name": "Sales Agent",
  "email": "agent@example.test",
  "password": "a-fictional-password"
}
```

The password is stored as a bcrypt hash. Registration normalizes the email to
lowercase and creates an active account. The existing required database role
is assigned internally; clients cannot provide or change it. A duplicate
email returns `409 Conflict`; invalid input returns `422 Unprocessable Entity`.

Response (`201 Created`):

```json
{
  "id": "uuid",
  "name": "Sales Agent",
  "email": "agent@example.test",
  "account_status": "ACTIVE",
  "created_at": "2026-11-30T12:00:00Z",
  "updated_at": "2026-11-30T12:00:00Z"
}
```

Neither the registration response nor any other user response includes a
password or password hash.

## Login

```http
POST /api/v1/auth/login
```

### Request

```json
{
  "email": "agent@primehomes.com",
  "password": "********"
}
```

### Response

```json
{
  "access_token": "jwt-token",
  "token_type": "bearer",
  "expires_in": 3600
}
```

Invalid credentials return `401 Unauthorized`. Tokens contain the user UUID
and expiry; invalid or expired tokens are rejected.

## List Users

```http
GET /api/v1/users?page=1&limit=20
Authorization: Bearer <access_token>
```

Authentication is required. `page` starts at 1 and `limit` must be between 1
and 100. The response is paginated, ordered newest first, and contains only
`id`, `name`, `email`, `account_status`, `created_at`, and `updated_at` per
user. Password hashes and roles are not returned.

```json
{
  "items": [],
  "page": 1,
  "limit": 20,
  "total": 0,
  "total_pages": 0
}
```

---

# 14. Current User

```http
GET /api/v1/auth/me
Authorization: Bearer <access_token>
```

Returns the authenticated user's safe profile. Missing, invalid, expired, or
inactive-user tokens return `401 Unauthorized`.

Example:

```json
{
  "id": "uuid",
  "name": "John Doe",
  "email": "john@example.com",
  "account_status": "ACTIVE",
  "created_at": "2026-11-30T12:00:00Z",
  "updated_at": "2026-11-30T12:00:00Z"
}
```

---

# 15. Lead Creation

## Endpoint

```http
POST /api/v1/leads
```

Purpose:

Create a new lead.

### Request

```json
{
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+2348012345678",
  "property_type": "APARTMENT",
  "transaction_type": "BUY",
  "bedrooms": 3,
  "location": "Lekki",
  "budget_max": 80000000,
  "currency": "NGN",
  "timeline": "WITHIN_3_MONTHS",
  "source": "WEBSITE"
}
```

---

# 16. Lead Creation Response

HTTP status:

```text
201 Created
```

Example:

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+2348012345678",
  "property_type": "APARTMENT",
  "transaction_type": "BUY",
  "location": "Lekki",
  "location_scope": null,
  "bedrooms": 3,
  "property_size_sqm": null,
  "budget_min": null,
  "budget_max": 80000000,
  "budget_is_approximate": null,
  "currency": "NGN",
  "timeline": "WITHIN_3_MONTHS",
  "status": "NEW",
  "classification": "HOT",
  "score": 80,
  "score_reason": "Intent: clear BUY intent (+20); property requirement: specific type APARTMENT; bedroom count or property size provided (+15); location: unknown location (+0); budget: clear budget or range (+20); timeline: within 3 months timeline (+15); contact: phone available, email available, name available (+10). Total: 80/100 (HOT).",
  "last_contacted_at": null,
  "source": "WEBSITE",
  "created_at": "2026-09-03T10:30:00Z",
  "updated_at": "2026-09-03T10:30:00Z"
}
```

`GET /api/v1/leads/{lead_id}` and `PATCH /api/v1/leads/{lead_id}` return the
same `LeadRead` fields. The `location`, `timeline`, and `source` response names
are serialization aliases for the model fields `preferred_location`,
`preferred_timeline`, and `lead_source`.

---

# 17. Get Lead

```http
GET /api/v1/leads/{lead_id}
```

Example:

```http
GET /api/v1/leads/550e8400-e29b-41d4-a716-446655440000
```

Returns the lead summary. This endpoint is not currently protected by the JWT user-authentication dependency.

---

# 18. Update Lead

```http
PATCH /api/v1/leads/{lead_id}
```

Use `PATCH` for partial updates.

Example:

```json
{
  "budget_max": 90000000,
  "timeline": "IMMEDIATE"
}
```

Response:

```text
200 OK
```

The backend should validate whether the requested changes are permitted.

---

# 19. Lead Status Update (Not Implemented)

There is no dedicated lead-status endpoint or transition workflow. A supported `status` may be supplied in `PATCH /api/v1/leads/{lead_id}`; this does not implement a full state-transition graph. The request/response example in earlier drafts is a future proposal only.

---

# 20. Lead Classification

Lead creation and relevant lead updates automatically calculate the authoritative score and classification in FastAPI. The supported classifications are HOT (80–100), WARM (60–79), and COLD (0–59). There is no separate `/qualify` endpoint. n8n must not calculate or override the stored score.

---

# 21. Lead List

```http
GET /api/v1/leads
```

Basic response:

```json
{
  "items": [],
  "page": 1,
  "limit": 20,
  "total": 0,
  "total_pages": 0
}
```

---

# 22. Lead Filtering

Currently supported query parameters:

```text
status
classification
transaction_type
search
```

Example:

```http
GET /api/v1/leads?classification=HOT&status=QUALIFIED
```

The `search` parameter matches lead name, email, phone, or preferred location.

```http
GET /api/v1/leads?search=lekki&transaction_type=BUY
```

---

# 23. Lead Sorting (Planned)

Sorting is not currently exposed by the lead-list endpoint. Planned sort fields:

```text
created_at
updated_at
score
next_follow_up_at
```

Example:

```http
GET /api/v1/leads?sort=score&order=desc
```

When implemented, the backend must validate allowed sort fields.

Arbitrary database expressions must never be accepted from clients.

---

# 24. Pagination

Initial pagination:

```text
page
limit
```

Example:

```http
GET /api/v1/leads?page=1&limit=20
```

Response:

```json
{
  "items": [],
  "page": 1,
  "limit": 20,
  "total": 120,
  "total_pages": 6
}
```

The API should impose a maximum page size.

Example:

```text
limit <= 100
```

---

# 25. Conversation Creation

```http
POST /api/v1/conversations
```

Example:

```json
{
  "lead_id": "lead-uuid",
  "channel": "WEB",
  "external_conversation_id": "provider-conversation-id"
}
```

`external_conversation_id` is optional.

Response:

```json
{
  "id": "conversation-uuid",
  "lead_id": "lead-uuid",
  "channel": "WEB",
  "external_conversation_id": "provider-conversation-id",
  "status": "ACTIVE",
  "started_at": "2026-09-03T10:30:00Z",
  "ended_at": null,
  "created_at": "2026-09-03T10:30:00Z",
  "updated_at": "2026-09-03T10:30:00Z"
}
```

Conversation creation and retrieval use this `ConversationRead` shape.

---

# 26. Get Conversation

```http
GET /api/v1/conversations/{conversation_id}
```

Returns conversation metadata.

Lead conversations can be listed with pagination:

```http
GET /api/v1/leads/{lead_id}/conversations?page=1&limit=20
```

The endpoint returns `items`, `page`, `limit`, `total`, and `total_pages`.

---

# 27. Get Conversation Messages

```http
GET /api/v1/conversations/{conversation_id}/messages
```

Example:

```http
GET /api/v1/conversations/550e8400-e29b-41d4-a716-446655440000/messages?page=1&limit=50
```

Response:

```json
{
  "items": [
    {
      "id": "message-1",
      "conversation_id": "conversation-uuid",
      "sender_user_id": null,
      "sender_type": "CUSTOMER",
      "direction": "INBOUND",
      "content": "I need a three bedroom apartment.",
      "external_message_id": null,
      "created_at": "2026-09-03T10:31:00Z"
    }
  ],
  "page": 1,
  "limit": 50,
  "total": 1,
  "total_pages": 1
}
```

---

# 28. Send Message

```http
POST /api/v1/conversations/{conversation_id}/messages
```

Request:

```json
{
  "sender_type": "CUSTOMER",
  "direction": "INBOUND",
  "content": "I am looking for a 3-bedroom apartment in Lekki."
}
```

`sender_type` must be `CUSTOMER`, `BOT`, `AGENT`, or `SYSTEM`; `direction`
must be `INBOUND` or `OUTBOUND`. `external_message_id` and `sender_user_id`
are optional.

Response:

```json
{
  "id": "message-uuid",
  "conversation_id": "conversation-uuid",
  "sender_user_id": null,
  "sender_type": "CUSTOMER",
  "direction": "INBOUND",
  "content": "I am looking for a 3-bedroom apartment in Lekki.",
  "external_message_id": null,
  "created_at": "2026-09-03T10:32:00Z"
}
```

Message creation currently validates and persists the message only; it does not dispatch an n8n workflow. Reusing an `external_message_id` within the same conversation returns `409 Conflict`.

---

# 29. Customer Chat Flow

For the public customer-facing chat, the expected flow is:

```text
Customer
   ↓
React
   ↓
POST /conversations/{id}/messages
   ↓
FastAPI
   ↓
Persist Message
   ↓
Trigger Processing
   ↓
n8n
   ↓
AI
   ↓
Extract Requirements
   ↓
Update Lead
   ↓
Generate Response
   ↓
Return/Deliver Response
```

---

# 30. Asynchronous Processing

AI processing may take longer than a normal API request.

The system should therefore support asynchronous processing.

Preferred architecture:

```text
POST message
      ↓
Save message
      ↓
Return acknowledgement
      ↓
Trigger workflow
      ↓
n8n
      ↓
AI processing
      ↓
Persist response
```

The API should not unnecessarily block the customer request while long-running processing occurs.

---

# 31. Message Processing Status (Not Implemented)

A message-processing state is not present in the current model or API. The following states are a proposal only:

Conceptually:

```text
RECEIVED
PROCESSING
PROCESSED
FAILED
```

Example:

```json
{
  "message_id": "uuid",
  "status": "PROCESSING"
}
```

---

# 32. n8n Webhook (Pending Selection)

No webhook path or FastAPI-to-n8n event contract is implemented or selected.
The backend settings include `n8n_webhook_url` and `n8n_webhook_secret`, but
the application does not currently use them. The default URL is a placeholder,
not an approved path or integration contract. Do not implement consumers
against paths proposed in older drafts. Select and standardize the trigger
path, payload, delivery, and authentication before workflow implementation.

---

# 33. FastAPI → n8n Event

Automatic dispatch when a message is created is not implemented. The event name, payload fields, authentication, and delivery guarantees are pending; no event JSON shown in earlier drafts is an approved contract. Once designed, n8n should retrieve additional context through FastAPI rather than connect directly to MySQL.

---

# 34. n8n → FastAPI

n8n may use the existing APIs for supported operations after service authentication is designed. Currently there is no dedicated service-to-service authentication.

Examples:

```text
PATCH /api/v1/leads/{lead_id}
POST /api/v1/conversations/{conversation_id}/messages
GET /api/v1/conversations/{conversation_id}
GET /api/v1/conversations/{conversation_id}/messages
```

n8n must not directly manipulate MySQL tables. There is no `/qualify` or activities endpoint.

---

# 35. Internal Service Authentication

Dedicated n8n-to-FastAPI service authentication is a pending decision and is not implemented. The existing user JWT flow is not a service credential. Do not use a user's email/password or user JWT as an assumed n8n authentication method. Store future credentials in the appropriate credential store, never in workflow code.

---

# 36. AI Extraction Contract (Internal Proposal, Not an API Schema)

The eventual AI-to-FastAPI field mapping is not implemented or finalized. Any internal AI output must be treated as untrusted and mapped only to supported lead request fields; `intent` and `confidence` are not accepted lead fields.

Example:

```json
{
  "intent": "BUY",
  "property_type": "APARTMENT",
  "bedrooms": 3,
  "location": "Lekki",
  "budget_min": null,
  "budget_max": 80000000,
  "currency": "NGN",
  "timeline": "WITHIN_3_MONTHS",
  "confidence": 0.94
}
```

AI output should be treated as **untrusted input**.

FastAPI must validate supported fields through the existing lead API before persistence. n8n must not write directly to the database.

---

# 37. AI Must Not Write Directly to the Database

Preferred:

```text
AI
 ↓
Structured JSON
 ↓
Validation
 ↓
Business Rules
 ↓
FastAPI
 ↓
Database
```

Avoid:

```text
AI
 ↓
Database
```

The AI model should never have unrestricted database access.

---

# 38. Partial Information

Customers may provide incomplete information.

Example:

```text
"I need a house in Lekki."
```

AI output:

```json
{
  "property_type": "HOUSE",
  "location": "Lekki",
  "transaction_type": null,
  "bedrooms": null,
  "budget_max": null,
  "timeline": null
}
```

The system should identify missing high-value information and continue the conversation.

---

# 39. Qualification Endpoint (Not Implemented)

```http
POST /api/v1/leads/{lead_id}/qualify
```

No `/qualify` route exists. FastAPI calculates score/classification on lead creation and relevant updates.

---

# 40. Lead Assignment (Not Implemented)

```http
POST /api/v1/leads/{lead_id}/assign
```

This is a legacy proposal only; there is no lead-assignment endpoint or assignment workflow.

Request:

```json
{
  "user_id": "sales-agent-uuid"
}
```

Response:

```json
{
  "lead_id": "lead-uuid",
  "assigned_to": "sales-agent-uuid",
  "assigned_at": "2026-09-03T11:00:00Z"
}
```

Only authorized users should be able to assign leads.

---

# 41. Follow-Up Management

Follow-up types are `CALL`, `EMAIL`, `WHATSAPP`, `MEETING`,
`PROPERTY_VIEWING`, and `OTHER`. Status is assigned by the API and is one of
`PENDING`, `COMPLETED`, or `CANCELLED`. Dates must include a timezone offset;
responses are normalized to UTC.

## Create Follow-Up

```http
POST /api/v1/follow-ups
```

Request:

```json
{
  "lead_id": "lead-uuid",
  "type": "CALL",
  "scheduled_at": "2026-09-04T10:00:00Z",
  "assigned_to": "sales-agent-uuid",
  "notes": "Discuss available 3-bedroom apartments."
}
```

`assigned_to` and `notes` are optional. The lead must exist; if provided, the
assigned user must exist. A successful response is `201 Created` with the
follow-up representation shown below and initial status `PENDING`.

## Retrieve Follow-Up

```http
GET /api/v1/follow-ups/{follow_up_id}
```

Returns `200 OK`, or `404 Not Found` when the follow-up does not exist.

## List a Lead's Follow-Ups

```http
GET /api/v1/leads/{lead_id}/follow-ups?page=1&limit=20
```

The endpoint returns `404 Not Found` for an unknown lead. `page` starts at 1;
`limit` must be between 1 and 100. Items are ordered by scheduled time
ascending, then ID ascending. Response:

```json
{
  "items": [],
  "page": 1,
  "limit": 20,
  "total": 0,
  "total_pages": 0
}
```

## Update Follow-Up

```http
PATCH /api/v1/follow-ups/{follow_up_id}
```

Only pending follow-ups may be updated. Supply one or more of `type`,
`scheduled_at`, `assigned_to`, or `notes`; omitted fields are preserved.
`assigned_to` may be `null` to clear the assignee. Status, completion time, and
lead ID cannot be changed through this endpoint. Invalid transitions return
`409 Conflict`.

## Complete or Cancel Follow-Up

```http
POST /api/v1/follow-ups/{follow_up_id}/complete
POST /api/v1/follow-ups/{follow_up_id}/cancel
```

Both operations require the current status to be `PENDING`; attempts to change
a completed or cancelled follow-up return `409 Conflict`. Completion sets
`status` to `COMPLETED` and `completed_at` to the current UTC time. Cancellation
sets `status` to `CANCELLED` and leaves `completed_at` unset.

The response representation contains:

```json
{
  "id": "follow-up-uuid",
  "lead_id": "lead-uuid",
  "assigned_to": "sales-agent-uuid",
  "type": "CALL",
  "scheduled_at": "2026-09-04T10:00:00Z",
  "completed_at": null,
  "status": "PENDING",
  "notes": "Discuss available 3-bedroom apartments.",
  "created_at": "2026-09-03T10:00:00Z",
  "updated_at": "2026-09-03T10:00:00Z"
}
```

---

# 44. Activity API (Not Implemented)

```http
GET /api/v1/leads/{lead_id}/activities
```

Returns the lead's activity timeline.

Example:

```json
{
  "items": [
    {
      "type": "LEAD_CREATED",
      "description": "Lead created from website.",
      "created_at": "2026-09-03T10:30:00Z"
    },
    {
      "type": "AI_PROCESSED",
      "description": "Customer requirements extracted.",
      "created_at": "2026-09-03T10:31:00Z"
    },
    {
      "type": "SCORE_CHANGED",
      "description": "Lead score changed from 55 to 82.",
      "created_at": "2026-09-03T10:32:00Z"
    }
  ]
}
```

---

# 45. Error Response Standard

All API errors should follow a consistent structure.

Example:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request contains invalid data.",
    "details": [
      {
        "field": "bedrooms",
        "message": "Bedrooms must be greater than zero."
      }
    ],
    "request_id": "req_123456"
  }
}
```

---

# 46. HTTP Status Codes

The API should use standard HTTP status codes.

| Status | Meaning |
|---|---|
| 200 | Successful request |
| 201 | Resource created |
| 202 | Request accepted for asynchronous processing |
| 204 | Successful request with no response body |
| 400 | Bad request |
| 401 | Authentication required |
| 403 | Insufficient permission |
| 404 | Resource not found |
| 409 | Conflict |
| 422 | Validation error |
| 429 | Rate limit exceeded |
| 500 | Internal server error |
| 502 | External service failure |
| 503 | Service unavailable |

---

# 47. Request ID

Every API request should have a request identifier.

Example:

```http
X-Request-ID: req_123456
```

If the client does not provide one, FastAPI should generate it.

The request ID should appear in:

- Logs
- Error responses
- Traces
- n8n workflow logs where appropriate

This is important for debugging distributed workflows.

---

# 48. Idempotency

Operations that can accidentally be repeated should support idempotency.

Example:

```http
Idempotency-Key: msg_external_123
```

This is especially important for:

- Webhooks
- Message ingestion
- Lead creation
- Notifications
- External integrations

---

# 49. Duplicate Lead Prevention

The system should attempt to prevent accidental duplicate leads.

Possible matching signals:

```text
phone
email
external_customer_id
active_conversation
```

However, matching must not automatically merge customers based on weak evidence.

A duplicate detection strategy should be explicitly defined before implementation.

---

# 50. Webhook Security

External webhook endpoints should validate:

- Authentication
- Signature where supported
- Timestamp
- Event ID
- Payload structure
- Idempotency

Never trust incoming webhook payloads blindly.

---

# 51. Rate Limiting

Public endpoints should eventually have rate limits.

Examples:

```text
Login
Chat message
Lead creation
Webhook endpoints
```

This protects the system against abuse and accidental traffic spikes.

---

# 52. CORS

The FastAPI API should only permit approved frontend origins.

Development:

```text
http://localhost:3000
```

Production should use the actual deployed React domain.

Avoid:

```text
allow_origins=["*"]
```

for authenticated production APIs unless there is a deliberate security reason.

---

# 53. API Logging

Logs should capture:

```text
request_id
endpoint
HTTP method
status code
duration
user/service identity
error code
```

Avoid logging:

```text
passwords
JWT tokens
API keys
database credentials
unnecessary customer PII
```

---

# 54. API Observability

The system should eventually support:

```text
Logs
Metrics
Tracing
```

Important metrics include:

```text
API response time
Error rate
AI processing time
n8n workflow failures
Lead processing latency
Message processing latency
```

---

# 55. API Timeout Rules

External calls must have timeouts.

For example:

```text
FastAPI → n8n
FastAPI → external services
n8n → AI provider
```

No external network request should be allowed to hang indefinitely.

---

# 56. Retry Strategy

Retries should be used carefully.

Good retry candidates:

```text
Temporary network failure
Temporary service unavailable
Transient database connection failure
```

Bad retry candidates:

```text
Validation errors
Authentication failures
Invalid business rules
```

Use exponential backoff where appropriate.

---

# 57. API and n8n Responsibility Boundary

The following division should be maintained.

### FastAPI

Responsible for:

```text
Authentication
Authorization
Validation
Business rules
Database access
Resource ownership
API contracts
```

### n8n

Responsible for:

```text
Workflow orchestration
Integrations
AI processing
Notifications
Scheduled workflows
Google Sheets synchronization
External automation
```

### React

Responsible for:

```text
UI
User interaction
Client state
API consumption
Form validation for UX
```

React validation does not replace backend validation.

---

# 58. API and AI Responsibility Boundary

AI is responsible for:

```text
Natural language understanding
Information extraction
Intent classification
Response generation
Conversation summarization
```

AI is not responsible for:

```text
Authentication
Authorization
Database integrity
Financial authorization
Lead ownership
Final business-rule enforcement
```

---

# 59. Intended API and n8n Flow (Not Implemented End-to-End)

The following is target architecture only. Current message creation saves the message but does not dispatch n8n; subsequent AI extraction, lead update, bot-message persistence, and website delivery are not automatically connected.

```text
POST /api/v1/conversations/{id}/messages
             │
             ▼
       FastAPI validates
             │
             ▼
       Save message
             │
             ▼
       Future FastAPI event dispatch
             │
             ▼
       AI extraction
             │
             ▼
       Structured output
             │
             ▼
       Validate data
             │
             ▼
       Update lead
             │
             ▼
       Calculate score
             │
             ▼
       Generate response
             │
             ▼
       Save bot message
             │
             ▼
       Website response delivery (mechanism pending)
             │
             ▼
       Notify sales if required
```

---

# 60. Example End-to-End Payload

Customer sends:

```text
Hi, I'm looking for a 3-bedroom apartment around Lekki.
My budget is around ₦80 million and I'd like to move in
within the next two months.
```

AI extraction:

```json
{
  "intent": "BUY",
  "property_type": "APARTMENT",
  "bedrooms": 3,
  "location": "Lekki",
  "budget_max": 80000000,
  "currency": "NGN",
  "timeline": "WITHIN_3_MONTHS",
  "confidence": 0.96
}
```

Backend validates:

```text
✓ property_type valid
✓ bedrooms valid
✓ budget valid
✓ location provided
✓ timeline valid
```

Lead becomes:

```text
Status:
QUALIFIED

Classification:
HOT

Score:
85
```

---

# 61. API Schema Management

FastAPI/Pydantic models should define request and response contracts.

Recommended structure:

```text
backend/
└── app/
    ├── api/
    │   └── routes/
    ├── schemas/
    ├── models/
    ├── services/
    ├── repositories/
    └── core/
```

Example:

```text
schemas/
├── auth.py
├── lead.py
├── conversation.py
├── message.py
├── follow_up.py
└── activity.py
```

---

# 62. Pydantic Schema Principle

Request models and database models should not automatically be treated as the same thing.

Use:

```text
API Schema
     ↓
Service
     ↓
Domain/Database Model
```

This protects the API contract from accidental database implementation changes.

---

# 63. API Documentation

FastAPI should automatically expose OpenAPI documentation.

Development endpoints:

```text
/docs
/redoc
```

These should be appropriately protected or disabled in production if required by the security posture.

The generated OpenAPI schema should remain synchronized with this specification.

---

# 64. API Testing

Every endpoint must have tests.

Minimum categories:

```text
Happy path
Validation
Authentication
Authorization
Not found
Duplicate requests
Database failure
External service failure
```

Example:

```text
POST /leads
```

Tests:

```text
✓ valid lead
✓ missing name
✓ invalid budget
✓ invalid property type
✓ unauthorized request
✓ duplicate request
```

---

# 65. Contract Testing

Frontend and backend should validate that their assumptions about the API remain synchronized.

For important endpoints:

```text
React
  ↕
API Contract
  ↕
FastAPI
```

A breaking API change should cause tests to fail before deployment.

---

# 66. Backward Compatibility

Avoid breaking existing consumers unnecessarily.

For example, changing:

```json
{
  "score": 85
}
```

to:

```json
{
  "lead_score": 85
}
```

is potentially a breaking API change.

Instead, introduce a versioned contract or migration strategy.

---

# 67. API Security Principles

The API must follow:

```text
Never trust client input.
Never expose secrets.
Validate every request.
Authorize every protected action.
Limit public endpoints.
Use HTTPS.
Use secure tokens.
Log safely.
Protect webhooks.
```

---

# 68. Environment Variables

Secrets and environment-specific configuration should use environment variables or a secure secrets manager.

Examples:

```text
DATABASE_URL
JWT_SECRET
N8N_WEBHOOK_URL
N8N_API_KEY
GOOGLE_SHEETS_CREDENTIAL
AI_PROVIDER_KEY
CORS_ORIGINS
```

Do not commit real credentials to Git.

---

# 69. API Environment Separation

The API should support:

```text
Development
Staging
Production
```

Each environment should have separate:

```text
Database
Credentials
n8n instance/workflows
AI configuration
Frontend origin
```

---

# 70. API Folder Structure

Recommended:

```text
backend/
│
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   └── routes/
│   │       ├── auth.py
│   │       ├── leads.py
│   │       ├── conversations.py
│   │       ├── messages.py
│   │       ├── follow_ups.py
│   │       └── activities.py
│   │
│   ├── schemas/
│   ├── models/
│   ├── services/
│   ├── repositories/
│   ├── database/
│   ├── middleware/
│   └── core/
│
├── tests/
│
├── alembic/
│
├── requirements.txt
└── README.md
```

The exact structure may evolve as implementation progresses.

---

# 71. Agentic Coding Rules

AI coding agents working on the API must follow these rules.

## Rule 1

Do not invent API endpoints without checking this specification.

## Rule 2

Do not change an existing endpoint contract without updating this document.

## Rule 3

Do not expose database models directly as API responses without deliberate schema design.

## Rule 4

Validate all external input.

## Rule 5

Never put secrets in source code.

## Rule 6

Do not allow React or n8n to communicate directly with MySQL.

## Rule 7

Do not allow AI to bypass application validation.

## Rule 8

Do not allow n8n to bypass API business rules unless explicitly designed as an internal trusted workflow.

## Rule 9

Every new endpoint requires tests.

## Rule 10

Breaking changes require versioning or an explicit migration plan.

---

# 72. Definition of Done

The API layer is considered MVP-ready when:

- [ ] FastAPI application is running.
- [ ] API versioning is implemented.
- [ ] Authentication is implemented.
- [ ] Authorization is implemented.
- [ ] Health endpoint exists.
- [ ] Lead endpoints exist.
- [ ] Conversation endpoints exist.
- [ ] Message endpoints exist.
- [ ] Qualification endpoint exists.
- [ ] Assignment endpoint exists.
- [ ] Follow-up endpoints exist.
- [ ] Activity endpoint exists.
- [ ] n8n integration contract is implemented.
- [ ] Error format is standardized.
- [ ] Request IDs are implemented.
- [ ] Idempotency is handled where required.
- [ ] Validation is implemented.
- [ ] Pagination is implemented.
- [ ] Filtering is implemented.
- [ ] API tests exist.
- [ ] OpenAPI documentation is available.
- [ ] Secrets are externalized.
- [ ] CORS is configured securely.
- [ ] Logging is implemented safely.
- [ ] API deployment configuration exists.

---

# 73. Final API Architecture

The final responsibility model should remain:

```text
                    CUSTOMER
                       │
                       ▼
                    REACT
                       │
                       │ HTTPS / JSON
                       ▼
                  ┌───────────┐
                  │  FastAPI  │
                  └─────┬─────┘
                        │
             ┌──────────┼──────────┐
             │          │          │
             ▼          ▼          ▼
          Database    n8n       Auth
             │          │
             │          ├──── AI
             │          ├──── Google Sheets
             │          └──── Notifications
             │
             ▼
           Leads
             │
       ┌─────┼─────┐
       ▼     ▼     ▼
    Scores Assign Follow-ups
       │
       ▼
    Activities
       │
       ▼
   Sales Team
```

The key principle is:

> **React is the presentation layer, FastAPI is the application/API boundary, MySQL is the system of record, n8n is the approved workflow orchestrator, and AI is an intelligence component—not the source of truth. Backend-to-n8n integration remains future work.**

This separation keeps the system understandable, testable, secure, and suitable for development by multiple engineers and AI coding agents.