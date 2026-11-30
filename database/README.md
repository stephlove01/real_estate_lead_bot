# Database

The implemented system of record is MySQL, accessed by FastAPI using SQLAlchemy. The MVP has exactly five application tables:

- `leads`
- `conversations`
- `messages`
- `follow_ups`
- `users`

Other tables listed in older specifications, including `roles`, `lead_scores`, `lead_assignments`, `activities`, and `integration_syncs`, are not part of the current schema.

## Database Access

Only the FastAPI backend connects to MySQL. The frontend and n8n must use FastAPI APIs; do not configure direct MySQL access in either component.

The current SQLAlchemy models and Alembic migrations under `backend/` define the implemented schema. Use the backend's configured environment for local development; do not copy credentials or database URLs into documentation.

PostgreSQL service names and connection examples in older documentation are obsolete and must not be used for this project. Verify the current backend configuration before choosing a local deployment method.
