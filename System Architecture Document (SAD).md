# System Architecture Document (SAD)

## PrimeHomes Realty — Real Estate Lead Bot

**Document:** System Architecture Document  
**Version:** 1.0  
**Status:** Current-state aligned; future capabilities are explicitly marked
**Product:** PrimeHomes Realty Real Estate Lead Bot  
**Architecture Style:** Modular Application + Workflow Orchestration  
**Frontend:** React  
**Backend:** FastAPI / Python  
**Automation:** n8n  
**Primary Database:** MySQL
**ORM:** SQLAlchemy
**Operational Data / Reporting:** Google Sheets (future secondary integration)
**AI Provider:** Google Gemini (approved; integration not yet implemented)

## Implementation Baseline

This document distinguishes the implemented MVP from the intended architecture. The implemented backend is FastAPI with SQLAlchemy and MySQL. The existing MVP database contains exactly five application tables: `leads`, `conversations`, `messages`, `follow_ups`, and `users`. There are no separate roles, lead-score, assignment, activity, or integration-sync tables in the current schema.

The backend currently implements lead, conversation, message, follow-up, and basic user authentication APIs. FastAPI owns validation, persistence, and authoritative lead scoring. The React frontend, n8n workflows, Gemini integration, and Google Sheets reporting integration are not implemented. Backend-to-n8n dispatch, dedicated service authentication, event idempotency, due-follow-up retrieval, and website response delivery remain future work or pending decisions.

The settings include `n8n_webhook_url` and `n8n_webhook_secret`, but the
application does not currently use them. The default webhook URL is a
placeholder; it does not select an approved path or define an integration
contract.

---

# 1. Purpose

This document defines the technical architecture of the PrimeHomes Realty Real Estate Lead Bot.

The purpose of this document is to establish:

- System components
- Component responsibilities
- Service boundaries
- Communication patterns
- Data ownership
- Data flow
- API boundaries
- AI responsibilities
- n8n responsibilities
- Database responsibilities
- Security boundaries
- Failure handling
- Scalability considerations
- Deployment boundaries
- Architectural constraints

This document serves as the primary technical reference for developers, technical stakeholders, and AI coding agents working on the system.

---

# 2. Architectural Goals

The architecture should enable the system to:

1. Receive customer enquiries.
2. Process natural-language messages.
3. Extract structured lead information.
4. Maintain conversation context.
5. Qualify leads.
6. Persist lead information.
7. Notify sales representatives.
8. Allow sales representatives to manage leads.
9. Track lead lifecycle.
10. Support automated follow-up.
11. Handle failures gracefully.
12. Scale as enquiry volume increases.
13. Remain maintainable by a small engineering team.
14. Be understandable by AI coding agents.

---

# 3. Architecture Principles

## 3.1 Separation of Responsibilities

Each component must have a clearly defined responsibility.

```text
React
  → User Interface

FastAPI
  → Application API + Business Logic

n8n
  → Workflow Orchestration + Integrations

AI
  → Language Understanding + Extraction

MySQL
  → System of Record

Google Sheets
  → Operational Reporting / Lightweight Business Views
```

A component should not perform another component's responsibility simply because it is technically possible.

---

# 3.2 AI Is Not the Source of Truth

AI output must be treated as an interpretation of customer input.

AI should not directly determine critical system state without validation.

For example:

```text
Customer Message
       ↓
AI Extraction
       ↓
Validation
       ↓
Business Rules
       ↓
Database
```

Not:

```text
Customer Message
       ↓
AI
       ↓
Database
```

---

# 3.3 Deterministic Logic Should Remain Deterministic

The following should primarily be handled by traditional application code or explicit workflow rules:

- Validation
- Lead scoring
- State transitions
- Authentication
- Authorization
- Data persistence
- Calculations
- Permission checks
- Retry logic

AI should primarily handle:

- Natural-language understanding
- Entity extraction
- Intent detection
- Conversation assistance
- Summarization
- Response generation

---

# 3.4 MySQL Is the System of Record

MySQL is the authoritative source for core application data, accessed through FastAPI.

Google Sheets must not silently become an alternative source of truth.

```text
MySQL
     ↑
 System of Record
```

Google Sheets can receive synchronized information for:

- Reporting
- Sales visibility
- Operational workflows
- Exports
- Lightweight analysis

---

# 3.5 n8n Is the Workflow Orchestrator

n8n is responsible for coordinating processes between systems.

n8n should not become the application's primary business database.

Its primary role is:

```text
Trigger
  ↓
Orchestrate
  ↓
Transform
  ↓
Call Services
  ↓
Handle Workflow
  ↓
Notify
```

---

# 3.6 Human-in-the-Loop

Human intervention is a business requirement, but full handoff, lead assignment, and assignment APIs are not implemented.

AI should be able to hand conversations or leads to sales representatives when:

- The customer requests a human.
- AI confidence is low.
- The enquiry is complex.
- The lead is high-value.
- Negotiation begins.
- The AI cannot safely answer.
- A business rule requires human approval.

---

# 4. High-Level Architecture

The implemented data path and approved, partly future automation boundary are:

```text
Customer
   ↓
React website chat (planned)
   ↓
FastAPI ───────────────→ MySQL
   │                     (exactly five MVP tables)
   └··· planned event/API calls ···→ n8n
                                      ├── Google Gemini
                                      ├── Notifications
                                      └── Google Sheets (future)
```

The frontend must communicate with FastAPI, not directly with n8n. n8n must use FastAPI APIs for business data and must never connect directly to MySQL. FastAPI-to-n8n dispatch and the website's delivery mechanism for asynchronous bot responses are not implemented or finalized.

---

# 5. Architecture Components

## 5.1 React Frontend

### Responsibility

React is the approved frontend. A React customer chat and internal sales interface are target capabilities; frontend implementation is not present yet.

### Customer-facing functionality

- Chat interface
- Lead capture
- Conversation display
- Bot responses
- Loading states
- Error states
- Contact information collection

### Proposed sales-facing functionality

- Login
- Lead dashboard
- Lead details
- Lead status
- Lead assignment
- Conversation history
- Follow-up notes
- Follow-up dates
- Lead filtering

### React must not

- Contain core business rules.
- Directly access the SQL database.
- Contain database credentials.
- Call AI providers directly for production workflows.
- Implement lead scoring independently of the backend.

Communication should occur through the FastAPI API.

---

# 6. FastAPI Backend

FastAPI is the implemented application API and system boundary for database and business operations.

## Responsibilities

- API endpoints
- Request validation
- Response validation
- Authentication
- Authorization
- Business logic
- Lead management
- Conversation management
- Database interaction
- State transitions
- Lead scoring
- Internal API integration
- Security controls

### Implemented API capabilities

```text
POST  /api/v1/leads
GET   /api/v1/leads
GET   /api/v1/leads/{lead_id}
PATCH /api/v1/leads/{lead_id}
POST  /api/v1/conversations
GET   /api/v1/conversations/{conversation_id}
GET   /api/v1/leads/{lead_id}/conversations
POST  /api/v1/conversations/{conversation_id}/messages
GET   /api/v1/conversations/{conversation_id}/messages
POST  /api/v1/follow-ups
GET   /api/v1/follow-ups/{follow_up_id}
GET   /api/v1/leads/{lead_id}/follow-ups
PATCH /api/v1/follow-ups/{follow_up_id}
POST  /api/v1/follow-ups/{follow_up_id}/complete
POST  /api/v1/follow-ups/{follow_up_id}/cancel
POST  /api/v1/auth/register
POST  /api/v1/auth/login
GET   /api/v1/auth/me
GET   /api/v1/users
```

Exact request and response schemas are in `API Specification.md`. JWT authentication currently protects `/api/v1/auth/me` and `/api/v1/users`; the business APIs do not have dedicated n8n service authentication. There is no `/api/v1/chat`, global due-follow-up, lead-assignment, activity, or lead-qualification endpoint.

---

# 7. n8n Workflow Engine

n8n is the approved automation and orchestration layer, but no project workflows are implemented yet.

## Responsibilities

- Trigger workflows
- Call AI services
- Process workflow data
- Integrate external systems
- Send notifications
- Synchronize selected data with Google Sheets
- Trigger follow-up workflows
- Execute scheduled jobs
- Handle workflow-level retries
- Route events

### Intended workflow (backend dispatch remains unimplemented)

```text
FastAPI event dispatch (not implemented; trigger contract/path pending)
      ↓
Validate Event
      ↓
Retrieve Conversation
      ↓
AI Processing
      ↓
Validate AI Output
      ↓
Call supported FastAPI APIs
      ↓
Send Customer Response
      ↓
Notify Sales Team
```

---

# 8. AI Processing Layer

Google Gemini is the approved AI provider for natural-language interpretation and response generation. Its n8n credential, model choice, and integration are not verified or implemented; API keys must be configured through n8n Credentials and must not be hard-coded.

## Responsibilities

### Intent Detection

Determine whether the customer is:

```text
BUYING
RENTING
SELLING
LAND_ENQUIRY
PROPERTY_ENQUIRY
GENERAL_ENQUIRY
UNKNOWN
```

### Entity Extraction

Extract:

```text
name
email
phone
property_type
bedrooms
location
budget
transaction_type
timeline
```

### Missing Information Detection

Determine which required fields remain unknown.

### Response Generation

Generate appropriate customer-facing responses.

### Conversation Summarization

Create concise summaries for sales representatives.

---

# 9. AI Output Contract

AI responses should be structured.

Example:

```json
{
  "intent": "BUY",
  "confidence": 0.94,
  "extracted_data": {
    "property_type": "apartment",
    "bedrooms": 3,
    "location": "Lekki",
    "budget_max": 80000000,
    "currency": "NGN",
    "timeline": "WITHIN_3_MONTHS"
  },
  "missing_fields": [
    "phone"
  ],
  "suggested_action": "ASK_FOR_PHONE",
  "response": "Great. Could you please provide your phone number so our team can contact you?"
}
```

AI output must be validated against a defined schema before being used by the application.

---

# 10. AI Confidence

AI extraction should include confidence information where supported.

Example:

```text
location confidence: 0.96
property type confidence: 0.91
budget confidence: 0.99
timeline confidence: 0.61
```

Low-confidence information should not automatically become authoritative customer data.

Example:

```text
confidence < threshold
        ↓
Ask clarification
```

---

# 11. Lead Qualification Engine

Lead qualification should be deterministic wherever possible.

Architecture:

```text
AI Extraction
      ↓
Structured Lead Data
      ↓
Validation
      ↓
Qualification Rules
      ↓
Lead Score
      ↓
Lead Classification
```

The implemented service awards points for transaction type (+20), property type (+10), bedroom or size requirements (+5), location (+8 general or +15 specific), budget (+10 approximate or +20 clear), timeline (5–20), and contact details (name +2, email +3, phone +5). The score is bounded to 0–100 and classified as:

```text
80–100 → HOT
60–79  → WARM
0–59   → COLD
```

FastAPI's existing lead-scoring service owns the authoritative score and classification. Gemini may extract information or suggest next questions, but n8n and Gemini must not independently calculate the stored score. `UNQUALIFIED` is not an implemented classification.

---

# 12. MySQL Database

MySQL is the implemented system of record, accessed by FastAPI using SQLAlchemy. The current MVP schema contains exactly these five application tables:

```text
users
leads
conversations
messages
follow_ups
```

The implemented relationships are user-to-assigned follow-ups/messages where supported, lead-to-conversations, lead-to-follow-ups, and conversation-to-messages. Lead score and classification are fields on the lead; there are no separate score, role, assignment, activity, or integration tables. Any additional entities listed in older design material are future proposals only. n8n and the frontend must never access MySQL directly.

---

# 13. Google Sheets

Google Sheets is approved only as a future secondary reporting integration; synchronization is not implemented.

Possible use cases:

```text
SQL Database
      ↓
n8n
      ↓
Google Sheets
```

Examples:

- Sales team export
- Daily lead report
- Lead summary
- Management reporting
- Lightweight operational tracking

### Important Rule

If SQL and Google Sheets contain conflicting information:

```text
SQL Database = authoritative
Google Sheets = secondary
```

The synchronization process must be documented.

---

# 14. Notification Layer

Sales notifications are a planned capability, not an implemented integration. The delivery channel and notification workflow have not been selected.

Potential channels:

- Email
- Slack
- Telegram
- WhatsApp
- Microsoft Teams

The initial implementation can select one or more channels.

### Notification example

```text
🔥 HOT LEAD

Customer: John Doe
Intent: Buying
Property: 3 Bedroom Apartment
Location: Lekki
Budget: ₦80,000,000
Timeline: Within 2 Months
Lead Score: 88

Action:
Contact customer immediately.
```

Any future notification should occur only after FastAPI has successfully persisted the authoritative lead data.

---

# 15. Website Chat Message Flow

## Implemented

The backend can create leads, conversations, and inbound/outbound messages through the documented FastAPI endpoints. Message creation validates and persists the message. There is no `/api/v1/chat` endpoint, automatic n8n dispatch, AI processing, or confirmed asynchronous response-delivery mechanism.

## Intended flow (not end-to-end implemented)

1. The React website chat sends a message to FastAPI.
2. FastAPI validates and stores the inbound message.
3. FastAPI dispatches a processing event to n8n. The event contract and webhook path are pending selection and implementation.
4. n8n retrieves conversation and lead context through FastAPI and calls Gemini using an n8n Credential.
5. n8n submits extracted, supported lead fields to FastAPI.
6. FastAPI validates changes and recalculates the authoritative score.
7. n8n generates a customer response and saves it through the message API.
8. The website retrieves/displays that response through a delivery mechanism still to be agreed.
9. Notifications and Google Sheets reporting may be added later.

---

# 16. Conversation Architecture

A customer conversation should be represented separately from the lead.

```text
Customer
    ↓
Conversation
    ↓
Messages
    ↓
Lead
```

A conversation may contain multiple messages.

Example:

```text
Conversation #123

Message 1:
"I need a house."

Message 2:
"I want to buy."

Message 3:
"3 bedroom."

Message 4:
"Somewhere around Lekki."

Message 5:
"Budget is 80m."
```

The system should combine the relevant conversation context when processing subsequent messages.

---

# 17. Lead State Management

The current lead API validates supported status values and allows status updates through `PATCH /api/v1/leads/{lead_id}`. It does not implement a full state-transition graph, assignment, or handoff. Any lifecycle beyond the current schema/API is future work and must not be presented as implemented.

---

# 18. Event-Driven Interactions

Event-driven integration is an approved architectural direction, but no backend event dispatcher or n8n webhook contract is implemented. Potential future event types include:

Example:

```text
LeadCreated
LeadQualified
LeadScored
LeadAssigned
CustomerReplied
FollowUpDue
LeadConverted
LeadLost
```

Example:

```text
LeadQualified
      ↓
     n8n
      ↓
 ┌────┴───────────┐
 ↓                ↓
Notify Sales   Update Sheet
```

When designed, events should contain only identifiers needed for n8n to retrieve authoritative context through FastAPI. Event schema, delivery, authentication, retries, and deduplication are pending.

---

# 19. Synchronous vs Asynchronous Processing

Not every operation should happen in a single HTTP request.

### Synchronous

Use synchronous processing for operations requiring immediate responses.

Examples:

```text
Authentication
Basic validation
Simple CRUD
Dashboard queries
```

### Asynchronous

Use asynchronous processing for operations that may take longer.

Examples:

```text
AI processing
Notifications
Google Sheets synchronization
Follow-up automation
Long-running workflows
```

Proposed pattern (not currently implemented):

```text
React
   ↓
FastAPI creates inbound message
   ↓
FastAPI dispatches event to n8n (future)
   ↓
FastAPI returns saved message
```

Then:

```text
n8n retrieves/updates data through FastAPI APIs
   ↓
Gemini processing and external integrations
```

Messages have no processing-status field, and the website response-delivery mechanism is not defined.

---

# 20. Failure Handling

The architecture must assume that external systems can fail.

Potential failures:

```text
React failure
FastAPI failure
AI provider failure
n8n failure
SQL failure
Google Sheets failure
Notification failure
Network failure
```

---

## 20.1 AI Failure

If AI fails:

```text
AI Request
    ↓
Failure
    ↓
Retry
    ↓
If retry fails
    ↓
Fallback
    ↓
Human review / retry
```

The original customer message must not be lost.

---

## 20.2 Notification Failure

A notification failure must not roll back a successfully stored lead.

Example:

```text
Store Lead ✓
     ↓
Send Notification
     ↓
Failure
     ↓
Retry / Queue
```

The lead remains stored.

---

## 20.3 Google Sheets Failure

Google Sheets is secondary.

Therefore:

```text
SQL Save ✓
     ↓
Google Sheets
     ↓
Failure
```

must not cause the lead creation process to fail.

The synchronization can be retried later.

---

# 21. Idempotency

The message API rejects duplicate external message IDs within a conversation where supplied. Event-processing idempotency, retry-safe lead updates, follow-up reminder delivery tracking, and notification deduplication are not implemented and require explicit design.

For example:

```text
Same event ID
      ↓
Already processed?
      ↓
YES
      ↓
Do not process again
```

Future idempotency work is particularly important for:

- Webhooks
- n8n workflows
- Notifications
- Database updates
- External integrations

---

# 22. Security Architecture

## Implemented Authentication Scope

Registration and login issue JWT access tokens. JWT authentication currently protects `GET /api/v1/auth/me` and `GET /api/v1/users`. The lead, conversation, message, and follow-up APIs do not currently require authentication.

There is no dedicated service-to-service credential for n8n. Do not treat user email/password login or user JWTs as an approved n8n service-authentication mechanism.

## Not Implemented

Role-based authorization, lead assignment, and full human handoff are future work. The current users table does not imply these capabilities.

---

# 23. Secrets Management

Secrets must never be stored in:

```text
Source code
Git repository
Frontend JavaScript
README
Database records
```

Configuration examples (names are not proof that integrations are configured):

```text
DATABASE_URL
JWT_SECRET
```

The application JWT secret is configured through the existing environment setup. Gemini credentials must be created in n8n Credentials when that integration is implemented; no Gemini key or n8n credential is confirmed. Never place secrets in source code or workflow nodes.

---

# 24. API Security Boundary

The architecture should follow:

```text
Browser
   ↓
Public API
   ↓
FastAPI
   ↓
Internal Services
```

The browser should never directly access:

```text
SQL Database
AI Provider
n8n internal credentials
Google service credentials
```

---

# 25. Observability

Request/workflow correlation is a future observability requirement; end-to-end correlation across FastAPI, n8n, Gemini, and notifications is not implemented.

Example:

```text
request_id = req_abc123
```

This identifier can be used to trace:

```text
React
 ↓
FastAPI
 ↓
n8n
 ↓
AI
 ↓
SQL
 ↓
Notification
```

Logs should help answer:

- What happened?
- When did it happen?
- Which lead was affected?
- Which workflow processed it?
- Did AI succeed?
- Did database persistence succeed?
- Did notification succeed?

---

# 26. Logging

Logs should contain useful operational information without exposing sensitive data.

Example:

```text
INFO
lead_id=lead_123
event=lead_qualified
score=86
classification=HOT
```

Avoid logging:

```text
passwords
API keys
tokens
full sensitive customer data
```

---

# 27. Monitoring

The system should eventually monitor:

### Application

- API errors
- API latency
- Request volume

### AI

- AI failures
- AI latency
- Extraction failures
- Low-confidence responses

### n8n

- Workflow failures
- Workflow duration
- Retry count

### Database

- Connection failures
- Query performance
- Storage

### Business

- Number of leads
- Hot leads
- Conversion rate
- Follow-up rate

---

# 28. Scalability Strategy

The initial system should avoid premature complexity.

We do not need to begin with:

```text
20 microservices
Kafka
Kubernetes
Multiple databases
Complex event infrastructure
```

A more appropriate initial architecture is:

```text
React
   ↓
FastAPI
   ↓
MySQL

n8n
   ↕ FastAPI APIs only
Gemini / Notifications / scheduled workflows
```

As demand grows, individual components can be scaled independently.

---

# 29. Initial Deployment Model

A possible deployment:

```text
                INTERNET
                    │
                    ▼
             ┌─────────────┐
             │   React     │
             │   Frontend  │
             └──────┬──────┘
                    │
                    ▼
             ┌─────────────┐
             │   FastAPI   │
             │   Backend   │
             └──────┬──────┘
                    │                    ··· planned API/event integration
                    ▼                    ···
             ┌─────────────┐       ┌─────────────┐
             │    MySQL    │       │     n8n     │
             └─────────────┘       └──────┬──────┘
                                          ├── Gemini
                                          ├── Notifications
                                          └── Sheets (future)
```

The exact cloud provider and infrastructure will be defined later. n8n must not have database credentials or connect directly to MySQL.

---

# 30. Repository Architecture

Relevant current repository structure:

```text
├── backend/
│   ├── app/api/v1/
│   ├── app/core/
│   ├── app/db/
│   ├── app/models/
│   ├── app/repositories/
│   ├── app/schemas/
│   ├── app/services/
│   ├── alembic/
│   └── tests/
├── n8n/
│   ├── workflows/ (placeholder; no workflow JSON implemented)
│   └── README.md
├── frontend/ (React target; implementation not present)
├── docs/
├── API Specification.md
├── Database & Data Model Specification.md
├── AI Specification.md
└── System Architecture Document (SAD).md
```

The architecture/decision records are maintained under `docs/architecture/decisions/`.

---

# 31. Component Ownership Matrix

| Component | Responsibility | Implementation status |
|---|---|---|
| React | UI state and presentation | Approved target; frontend not implemented |
| FastAPI | API, validation, database operations, authoritative scoring | Implemented business boundary |
| n8n | Workflow orchestration and external integrations | Approved; workflows and backend dispatch not implemented |
| Gemini | Language interpretation, extraction, response suggestions | Approved provider; integration pending |
| MySQL | Persistent application data | Implemented system of record; five MVP tables |
| Google Sheets | Secondary reporting | Future integration only |
| Human sales team | Business decisions and customer contact | Assignment and handoff tooling not implemented |

---

# 32. Data Ownership Rules

## Lead

Authoritatively stored in:

```text
MySQL via FastAPI
```

## Conversation

Owned by:

```text
MySQL via FastAPI
```

## Message

Owned by:

```text
MySQL via FastAPI
```

## Lead Score

Owned by:

```text
FastAPI lead-scoring service
```

and persisted in SQL.

## Workflow State

n8n may own transient execution state. Authoritative lead, conversation, message, user, and follow-up records remain in MySQL through FastAPI. No business workflow state table or message-processing status currently exists.

## Reporting Copy

Owned by:

```text
Google Sheets
```

but derived from SQL.

---

# 33. Architectural Boundaries

The following boundaries must be maintained.

### Boundary 1

```text
React → FastAPI
```

Not:

```text
React → SQL
```

---

### Boundary 2

```text
FastAPI → MySQL
```

Not:

```text
React → SQL
```

---

### Boundary 3 (intended; not yet implemented)

```text
n8n → AI
```

through controlled integration.

---

### Boundary 4 (future)

```text
n8n → Google Sheets
```

for secondary synchronization.

---

### Boundary 5

```text
AI → Structured Output
```

then:

```text
Structured Output
      ↓
Validation
      ↓
Business Logic
```

AI must not bypass validation.

---

# 34. Architecture Decision Summary

The confirmed decisions and implementation status are:

| Decision | Choice |
|---|---|
| Frontend | React |
| Backend | FastAPI |
| Language | Python |
| Automation | n8n |
| Primary database | MySQL (implemented) |
| ORM | SQLAlchemy (implemented) |
| Application tables | leads, conversations, messages, follow_ups, users |
| Secondary operational storage | Google Sheets (future) |
| AI provider | Google Gemini (approved; integration pending) |
| Lead scoring | FastAPI deterministic rules (implemented: HOT 80–100, WARM 60–79, COLD 0–59) |
| Authentication | JWT user authentication (implemented for `/api/v1/auth/me` and `/api/v1/users`) |
| n8n service authentication | Pending decision; not implemented |
| Workflow orchestration | n8n (approved; workflows and dispatch pending) |
| Website response delivery | Pending decision |
| Due-follow-up retrieval | Missing global API; future work |
| Human escalation | Not implemented |
| Microservices | Not required for MVP |

---

# 35. Architectural Constraints

AI coding agents and developers must follow these constraints.

### Constraint 1

Do not introduce a new backend service without documenting the architectural reason.

### Constraint 2

Do not allow frontend code to directly access the database.

### Constraint 3

Do not store secrets in source code.

### Constraint 4

Do not allow AI-generated values to bypass validation.

### Constraint 5

Do not make Google Sheets the authoritative database.

### Constraint 6

Do not put core business logic inside React components.

### Constraint 7

Do not put all business logic inside n8n workflows.

### Constraint 8

Do not duplicate lead-scoring logic across frontend, backend and n8n.

### Constraint 9

Do not introduce microservices merely for organizational appearance.

### Constraint 10

Every major architectural change must be recorded as an ADR.

---

# 36. Future Architecture Evolution

The architecture should be capable of evolving toward:

```text
                         CUSTOMER
                            │
                            ▼
                     CHANNEL LAYER
              ┌─────────────┼─────────────┐
              │             │             │
           Website       WhatsApp       Email
              │             │             │
              └─────────────┼─────────────┘
                            ▼
                     API / Gateway
                            │
                            ▼
                    Lead Management
                            │
             ┌──────────────┼──────────────┐
             ▼              ▼              ▼
        AI Services   Qualification    Property
                       Engine           Matching
             │              │              │
             └──────────────┼──────────────┘
                            ▼
                      SQL Database
                            │
             ┌──────────────┼──────────────┐
             ▼              ▼              ▼
          Analytics       CRM          Automation
```

This is future scope, not an MVP requirement.

---

# 37. Architecture Status Checklist

| Area | Status |
|---|---|
| React-to-FastAPI and FastAPI-to-MySQL ownership boundary | Confirmed |
| Five-table MySQL MVP and FastAPI scoring ownership | Implemented |
| n8n orchestration and Gemini provider | Approved; integration pending |
| FastAPI-to-n8n event dispatch and webhook contract | Pending implementation and path selection |
| n8n service-to-service authentication | Pending decision |
| Event retries and idempotency | Not implemented |
| Website response delivery | Pending decision |
| Global due-follow-up retrieval and reminder idempotency | Not implemented |
| Human handoff and lead assignment | Not implemented |
| Google Sheets reporting | Future integration |

---

# 38. Relationship With Other Documents

This architecture document is the technical foundation for subsequent engineering documents.

```text
PRD
 │
 │ Product Requirements
 ▼
SYSTEM ARCHITECTURE
 │
 ├───────────────┐
 ▼               ▼
DATABASE       API CONTRACT
DESIGN         SPECIFICATION
 │               │
 └───────┬───────┘
         ▼
TECHNICAL SPECIFICATIONS
         │
         ├──────────────┐
         ▼              ▼
       n8n             React
     Workflows        Features
         │              │
         └──────┬───────┘
                ▼
          IMPLEMENTATION
                │
                ▼
              TESTS
```

---

# 39. Final Architectural Principle

The Real Estate Lead Bot should be treated as a **small distributed business system**, even though its first implementation can remain relatively simple.

The architecture should optimize for:

```text
Clarity
   +
Reliability
   +
Maintainability
   +
Observability
   +
AI-Agent Compatibility
   +
Controlled Complexity
```

The system should not be designed around:

```text
"How many technologies can we use?"
```

Instead, every technology must have a clear responsibility.

The implemented application data path is:

```text
React
  ↓
FastAPI
  ↓
MySQL
```

The approved automation direction, pending integration work, is:

```text
FastAPI ⇄ n8n → Google Gemini / external integrations
```

The frontend is not implemented, and n8n must communicate with FastAPI rather than MySQL. Keep business-critical state and data ownership inside FastAPI and MySQL, not AI prompts or automation workflows.