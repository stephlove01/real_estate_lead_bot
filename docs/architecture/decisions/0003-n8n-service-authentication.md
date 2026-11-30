# ADR 0003: n8n service-to-service authentication

**Status:** Pending decision

## Context

n8n will need to call protected FastAPI operations when workflow integration is implemented. The current authentication API issues user JWTs through email/password login; it is not a service identity mechanism.

## Decision

No service-to-service authentication method is approved yet. Do not use a human user's password or user JWT as an n8n credential, and do not assume an existing service-token endpoint or authentication dependency.

## Options to evaluate

- A dedicated API key or service token with explicit scope, rotation, and revocation.
- OAuth2 client credentials or another service identity mechanism supported by deployment infrastructure.

The chosen option must be stored in n8n Credentials and verified by FastAPI. The decision must account for the fact that current business endpoints do not require authentication.

## Consequences

Workflow implementation that calls FastAPI is blocked until the service identity and its authorization scope are selected and implemented. Do not expose secrets in workflow exports or logs.
