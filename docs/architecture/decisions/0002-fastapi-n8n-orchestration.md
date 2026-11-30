# ADR 0002: FastAPI-to-n8n workflow orchestration boundary

**Status:** Accepted architecture; integration pending

## Context

The system needs AI-assisted website-chat processing and external workflow automation without transferring business-data ownership out of the application.

## Decision

FastAPI remains responsible for validation, business rules, authoritative lead scoring, and persistence. n8n is the approved orchestrator for Gemini interactions, external integrations, notifications, and scheduled automation. n8n must call FastAPI APIs and must never connect directly to MySQL. The React frontend communicates with FastAPI, not n8n.

## Implementation status

Conversation and message APIs exist, but message creation does not dispatch an event to n8n. No workflow JSON, backend dispatch, event contract, or webhook path is implemented or selected. Do not copy webhook paths or payloads from older drafts as if they were approved.

## Consequences

Before implementing workflows, select and document the trigger contract, authentication, delivery/retry behavior, and event idempotency. Configure Gemini through n8n Credentials; the model selection and provider credential are not confirmed.
