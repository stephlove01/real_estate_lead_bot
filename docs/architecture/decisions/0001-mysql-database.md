# ADR 0001: MySQL for the MVP database

**Status:** Accepted and implemented

## Context

PrimeHomes Realty needs a relational system of record for lead and conversation management. The existing backend uses SQLAlchemy with MySQL.

## Decision

Use MySQL as the MVP database. FastAPI is the only application component that accesses it; n8n and the frontend communicate with FastAPI APIs instead of connecting directly.

The implemented MVP has exactly five application tables: `leads`, `conversations`, `messages`, `follow_ups`, and `users`. Other entities described in earlier drafts are future proposals and are not present tables.

## Consequences

- FastAPI owns validation, database operations, persistence, and authoritative lead scoring.
- Schema changes require the project's migration process and approval.
- Reporting systems such as Google Sheets remain secondary future integrations.
