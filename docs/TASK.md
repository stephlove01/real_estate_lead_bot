# TASK.md

# PrimeHomes Realty — Real Estate Lead Bot
## Project Task Tracker

> **Purpose:** Track all development tasks required to build, test, and deploy the Real Estate Lead Bot.

---

## 1. Project Status

**Overall Status:** 🟡 Implementation in Progress
**Current Phase:** MySQL/SQLAlchemy backend, lead scoring, management/authentication APIs, seed tooling, and backend tests are implemented. The existing MySQL baseline stamp and seed application were verified in prior operations; the migration upgrade has not been run. Frontend, n8n/Gemini workflows, website response delivery, and production deployment remain pending.
**MVP Status:** In progress; the customer-facing frontend and end-to-end automation are not implemented

### Status Legend

- ⬜ Not Started
- 🟡 In Progress
- 🟢 Completed
- 🔴 Blocked
- ⏸️ On Hold

---

# 2. Development Roadmap

```text
DOCUMENTATION
     ↓
PROJECT SETUP
     ↓
DATABASE
     ↓
BACKEND API
     ↓
FRONTEND
     ↓
N8N AUTOMATION
     ↓
AI PROCESSING
     ↓
LEAD QUALIFICATION
     ↓
SALES DASHBOARD
     ↓
TESTING
     ↓
VPS DEPLOYMENT
     ↓
MVP COMPLETE
```

---

# 3. Documentation

## Requirements

- [x] Define business problem
- [x] Define product goal
- [x] Define target users
- [x] Define MVP scope
- [x] Define success criteria
- [x] Define core customer information
- [x] Define property information
- [x] Define customer intent
- [x] Define lead qualification requirements

## System Documentation

- [x] PRD
- [x] Database design
- [x] API specification
- [x] n8n workflow specification
- [x] AI specification
- [x] UI/UX specification
- [x] README
- [x] Development setup
- [x] Lead qualification specification
- [x] Testing specification
- [x] Deployment specification
- [x] Environment configuration
- [x] System Architecture Document aligned with the implemented backend
- [x] Architecture decision records distinguish accepted and pending decisions
- [ ] Operations runbook
- [x] Implementation tracker

---

# 4. Project Foundation

## Repository

- [x] Create project repository
- [ ] Create initial branch structure
- [x] Create `.gitignore`
- [x] Create `.env.example`
- [x] Create README
- [x] Create documentation folders
- [x] Create frontend directory
- [x] Create backend directory
- [x] Create n8n directory
- [x] Create database directory
- [x] Create backend tests directory

## Development Environment

- [ ] Install Node.js
- [ ] Install Python
- [x] Verify Python and Node.js
- [ ] Create Python virtual environment
- [ ] Install backend dependencies
- [ ] Install frontend dependencies
- [ ] Verify MySQL installation
- [ ] Configure n8n
- [ ] Verify n8n
- [x] Configure environment variables
- [ ] Verify all services locally

---

# 5. Database

## MySQL Setup

- [x] Create MySQL database
- [x] Configure database connection
- [x] Create SQLAlchemy models
- [x] Create approved MVP database tables
- [x] Verify created table structure and database connectivity
- [x] Implement reusable SQLAlchemy engine, session factory, and request dependency
- [x] Implement Lead Repository operations
- [x] Configure Alembic
- [x] Create and review the five-table Alembic baseline migration
- [x] Review initial migration operations
- [x] Verify existing MySQL schema read-only before baseline
- [x] Stamp existing database at the reviewed revision (`cac1198de4b0`; post-stamp schema verification passed)
- [ ] Apply the baseline migration to a new disposable database (not executed)
- [x] Implement fictional, idempotent development seed data and tests
- [x] Apply and verify development seed data in MySQL (18 rows; no skipped records)

## Core Tables

The MVP model scope is limited to the five approved tables below; the other listed tables are deferred.

- [x] `users`
- [ ] `roles`
- [x] `leads`
- [x] `conversations`
- [x] `messages`
- [ ] `lead_scores`
- [ ] `lead_assignments`
- [x] `follow_ups`
- [ ] `activities`
- [ ] `integration_syncs`

## Database Validation

- [x] Test relationships
- [x] Test constraints
- [x] Test indexes
- [x] Test timestamps
- [x] Test UUID generation
- [x] Test duplicate message prevention
- [x] Test Lead Repository persistence and filters
- [x] Test session commit, rollback, and cleanup
- [x] Test Alembic configuration and revision registration
- [ ] Execute migration DDL against a disposable database

---

# 6. FastAPI Backend

## Project Setup

- [x] Create FastAPI application
- [x] Configure application settings
- [x] Configure MySQL database connection
- [ ] Configure logging
- [x] Configure CORS
- [x] Configure API versioning
- [x] Add health endpoint

## Authentication

- [x] Implement login and registration
- [x] Implement JWT authentication
- [x] Implement password hashing
- [ ] Implement role-based authorization (the user role is not used for permissions)
- [x] Protect current-user and user-list endpoints

## Lead APIs

- [x] `POST /api/v1/leads`
- [x] `GET /api/v1/leads`
- [x] `GET /api/v1/leads/{id}`
- [x] `PATCH /api/v1/leads/{id}`
- [x] Update supported lead status through `PATCH /api/v1/leads/{id}` (no separate transition workflow)
- [ ] Lead assignment
- [ ] Dedicated qualification endpoint (score is recalculated on lead create/update)
- [x] Lead filtering
- [x] Lead search
- [x] Lead pagination

## Conversation APIs

- [x] Create conversation
- [x] Get conversation
- [x] List lead conversations
- [x] Get conversation messages
- [x] Create customer message
- [x] Create bot message
- [ ] Message processing status
- [x] Message idempotency

## Follow-Up APIs

- [x] Create follow-up
- [x] Get follow-up
- [x] List lead follow-ups with pagination
- [x] Update pending follow-up
- [x] Complete follow-up with status transition validation
- [x] Cancel follow-up with status transition validation
- [ ] Global due-follow-up retrieval and reminder-delivery idempotency

## Activity APIs

- [ ] Create activity
- [ ] Get activity history
- [ ] Track assignment
- [ ] Track status changes

---

# 7. React Frontend

## Customer Interface

- [ ] Create React application
- [ ] Create customer layout
- [ ] Build chat interface
- [ ] Build message component
- [ ] Build message input
- [ ] Add send functionality
- [ ] Add loading state
- [ ] Add typing indicator
- [ ] Add failed-message state
- [ ] Add retry functionality
- [ ] Add conversation persistence

## Lead Information

- [ ] Display extracted customer information
- [ ] Display property requirements
- [ ] Display lead status where appropriate
- [ ] Add optional lead form
- [ ] Add progressive information collection

## Sales Dashboard

- [ ] Dashboard layout
- [ ] Lead list
- [ ] Lead search
- [ ] Lead filtering
- [ ] Lead sorting
- [ ] Lead details
- [ ] Conversation history
- [ ] Lead score display
- [ ] Lead classification display
- [ ] Lead status update
- [ ] Lead assignment
- [ ] Follow-up management
- [ ] Activity timeline

---

# 8. n8n Automation

## Core Workflow

### `PRH-LEAD-PROCESS-MESSAGE`

- [ ] Create webhook
- [ ] Authenticate webhook
- [ ] Validate incoming event
- [ ] Check idempotency
- [ ] Retrieve lead context
- [ ] Retrieve conversation history
- [ ] Send message to AI
- [ ] Validate AI output
- [ ] Merge extracted information
- [ ] Check missing information
- [ ] Trigger qualification
- [ ] Generate response
- [ ] Save response
- [ ] Return/send response

## Qualification Workflow

### `PRH-LEAD-QUALIFY`

- [ ] Submit extracted fields to FastAPI for validation and authoritative score recalculation
- [ ] Route using the classification returned by FastAPI

## Sales Notification

### `PRH-LEAD-NOTIFY-SALES`

- [ ] Detect HOT lead
- [ ] Retrieve lead details
- [ ] Generate notification
- [ ] Send notification
- [ ] Record notification activity

## Follow-Up

### `PRH-FOLLOWUP-REMINDER`

- [ ] Detect due follow-ups
- [ ] Retrieve lead
- [ ] Send reminder
- [ ] Update follow-up status
- [ ] Record activity

## Google Sheets

### `PRH-SHEET-SYNC-LEAD`

- [ ] Create Google Sheet structure
- [ ] Configure authentication
- [ ] Create lead sync
- [ ] Handle updates
- [ ] Handle sync failures
- [ ] Prevent duplicate rows

## Error Handling

### `PRH-ERROR-HANDLER`

- [ ] Capture workflow errors
- [ ] Record error details
- [ ] Notify administrator where necessary
- [ ] Support retry
- [ ] Prevent customer data loss

---

# 9. AI

## AI Extraction

- [ ] Implement intent extraction
- [ ] Implement transaction type extraction
- [ ] Implement property type extraction
- [ ] Implement bedroom extraction
- [ ] Implement location extraction
- [ ] Implement budget extraction
- [ ] Implement timeline extraction
- [ ] Implement name extraction
- [ ] Implement email extraction
- [ ] Implement phone extraction
- [ ] Implement confidence score

## AI Response

- [ ] Create response-generation prompt
- [ ] Create clarification-question prompt
- [ ] Create human-handoff behavior
- [ ] Add conversation context
- [ ] Prevent unsupported claims
- [ ] Add fallback response

## AI Reliability

- [ ] Validate structured output
- [ ] Handle invalid AI output
- [ ] Handle AI timeout
- [ ] Handle AI failure
- [ ] Add retry strategy
- [ ] Version prompts
- [ ] Create evaluation dataset
- [ ] Run regression tests

---

# 10. Lead Qualification

## Scoring

- [x] Implement intent score
- [x] Implement property requirement score
- [x] Implement location score
- [x] Implement budget score
- [x] Implement timeline score
- [x] Implement contact information score

## Classification

- [x] Implement HOT
- [x] Implement WARM
- [x] Implement COLD

## Validation

- [x] Test score = 0
- [x] Test score = 100
- [x] Test classification boundaries
- [x] Test score recalculation
- [x] Test score reasons
- [x] Test incomplete leads

---

# 11. Customer Experience

- [ ] Customer sends message
- [ ] Message appears immediately
- [x] Conversation API accepts and persists messages
- [ ] AI processes message
- [ ] Lead information is extracted
- [ ] Missing information is identified
- [ ] Bot asks useful clarification
- [ ] Website-chat processing automatically creates or updates a lead
- [ ] Website-chat processing triggers authoritative lead scoring
- [ ] Customer receives response
- [ ] Sales team receives HOT lead notification
- [ ] Sales agent can view lead
- [ ] Sales agent can follow up

---

# 12. Testing

## Backend

- [x] Health endpoint test
- [x] Authentication and safe-user-profile tests
- [x] Lead API creation, retrieval, listing, update, scoring, and validation tests
- [x] Conversation and message creation, retrieval, ordering, pagination, and duplicate tests
- [x] Follow-up API tests using isolated SQLite
- [x] Follow-up pagination, update, completion, cancellation, and transition tests
- [x] Validation tests
- [x] Existing backend suite (latest recorded full run: 153 passed; not rerun during this documentation-only task)
- [ ] Role/permission authorization tests (role-based authorization is not implemented)

## Database

- [x] Model tests
- [x] Relationship tests
- [x] Constraint and index tests
- [ ] Migration tests
- [x] Transaction tests
- [x] Repository persistence tests
- [x] Session transaction and cleanup tests
- [x] Seed idempotency, rollback, and SQLite isolation tests

## AI

- [ ] BUY scenario
- [ ] RENT scenario
- [ ] LAND scenario
- [ ] Missing information
- [ ] Human-agent request
- [ ] Unclear message
- [ ] Ambiguous budget
- [ ] Hallucination prevention

## n8n

- [ ] Successful workflow
- [ ] Invalid input
- [ ] Duplicate event
- [ ] AI failure
- [ ] Database/API failure
- [ ] Notification failure
- [ ] Google Sheets failure

## Frontend

- [ ] Send message
- [ ] Receive response
- [ ] Loading state
- [ ] Error state
- [ ] Retry
- [ ] Lead list
- [ ] Lead details
- [ ] Lead update

## End-to-End

- [ ] Complete customer journey
- [ ] HOT lead journey
- [ ] Incomplete lead journey
- [ ] Human handoff journey
- [ ] Failed AI journey

---

# 13. VPS Deployment

## Server

- [ ] Provision VPS
- [ ] Install Ubuntu LTS
- [ ] Create deploy user
- [ ] Configure SSH
- [ ] Install Docker
- [ ] Install Docker Compose
- [ ] Configure firewall

## Application

- [ ] Clone repository
- [ ] Configure production `.env`
- [ ] Build frontend
- [ ] Build backend
- [ ] Select and configure the production MySQL deployment
- [ ] Configure n8n
- [ ] Configure Docker volumes
- [ ] Run migrations
- [ ] Start services

## Nginx

- [ ] Configure domain
- [ ] Configure API subdomain
- [ ] Configure n8n subdomain
- [ ] Configure reverse proxy
- [ ] Configure HTTPS
- [ ] Configure SSL renewal

## Production Validation

- [ ] Frontend accessible
- [ ] API accessible
- [ ] Database connected
- [ ] n8n accessible
- [ ] AI processing works
- [ ] Customer message works
- [ ] Sales notification works
- [ ] Google Sheets sync works
- [ ] Backups configured
- [ ] VPS restart tested

---

# 14. MVP Definition of Done

The MVP is complete when a customer can:

```text
Send Message
     ↓
React
     ↓
FastAPI
     ↓
n8n
     ↓
AI
     ↓
Extract Requirements
     ↓
Store Lead
     ↓
Calculate Score
     ↓
Classify Lead
     ↓
Generate Response
     ↓
Notify Sales if Required
```

And the sales team can:

- [ ] View the lead
- [ ] View conversation
- [ ] View extracted requirements
- [ ] View score
- [ ] View classification
- [ ] View/update status
- [ ] Take follow-up action

---

# 15. Current Priority

## 🔥 Next Tasks

1. [ ] Build the React customer chat and sales interface
2. [ ] Approve and implement the FastAPI-to-n8n event contract and service authentication
3. [ ] Select and implement website chat response delivery
4. [ ] Implement due-follow-up retrieval and reminder idempotency
5. [ ] Implement and test Gemini/n8n workflows without duplicating FastAPI business logic
6. [ ] Complete end-to-end testing and production deployment planning

---

# 16. Agentic Development Rule

When using an AI coding agent:

1. Read the relevant documentation first.
2. Check this task file before starting work.
3. Pick one task or a small related group.
4. Implement only that scope.
5. Run the relevant tests.
6. Update `IMPLEMENTATION.md`.
7. Mark the completed task here.
8. Do not silently change architecture.
9. Do not introduce unnecessary technologies.
10. If a requirement is unclear, stop and document the question before making a major assumption.

---

# 17. Task Completion Format

When completing a task, update:

```text
Task:
Status:
Implementation:
Files Changed:
Tests:
Notes:
Next Task:
```

---

# 18. Current Project Principle

> Build the simplest reliable system that solves the business problem.

Do not add technology, abstraction, infrastructure, or complexity unless there is a clear reason for it.
