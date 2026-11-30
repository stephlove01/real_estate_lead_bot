# ADR 0005: Scheduled follow-up retrieval and delivery

**Status:** Proposed; API and delivery decisions pending

## Context

The follow-up API supports create, retrieve, per-lead paginated listing, update, completion, and cancellation. It does not expose a global query for all due follow-ups. There is also no reminder delivery tracking or idempotency support.

## Proposed direction

Add a FastAPI-owned way for an authenticated workflow to retrieve a bounded, paginated set of due follow-ups using the scheduled time and supported status. The exact route, filtering fields, timezone semantics, and service-auth policy must be selected before implementation. n8n must not query MySQL directly.

Define reminder delivery state and an idempotency key/unique constraint before sending reminders. A retry must not send the same reminder twice, while a rescheduled follow-up must be eligible for a new reminder according to an explicitly chosen policy.

## Consequences

Scheduled n8n follow-up automation is blocked until due-item retrieval, service authentication, delivery channels, retry behavior, and reminder idempotency are designed and implemented. The existing complete/cancel actions describe follow-up lifecycle status, not reminder-delivery status.
