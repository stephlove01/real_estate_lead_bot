# ADR 0004: Website chat response delivery

**Status:** Pending decision

## Context

The message API can save inbound and outbound messages, but there is no end-to-end n8n event dispatch or confirmed way for the React website chat to receive an asynchronously generated response.

## Options

### Polling

The frontend can reuse the existing paginated, chronological `GET /api/v1/conversations/{conversation_id}/messages` endpoint. This requires little backend change, but repeated requests add latency and load. The endpoint has no cursor/`since` filter, processing status, or dedicated delivery acknowledgment; clients must avoid missing or re-rendering messages while paging. The business endpoint is currently not protected by user JWT authentication.

### Server-Sent Events (SSE)

SSE can deliver server-to-browser events over one-way HTTP and is suitable for bot responses. It requires a new authenticated streaming endpoint, connection lifecycle and reconnect behavior, event identifiers, and deployment/proxy support. The current backend has no SSE endpoint.

### WebSockets

WebSockets support bidirectional real-time chat but add connection management, authentication, reconnect, scaling, and operational complexity. No WebSocket endpoint currently exists.

### Synchronous request/response

Returning the AI response in the original message request avoids frontend polling, but the current API only persists messages and does not call n8n. Waiting for external AI and integrations would couple user latency and request reliability to the full workflow.

## Decision

No delivery mechanism is selected. Polling is a practical MVP candidate because the message-list API already exists, but it should be evaluated against the need for low latency, access control, and incremental retrieval before approval.

## Consequences

Agree on delivery semantics, authentication, ordering, and duplicate handling before implementing the website chat. Do not document any option as an existing capability.
