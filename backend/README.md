# Backend (FastAPI)

The implemented backend uses FastAPI, SQLAlchemy, and MySQL. It provides lead
management and scoring, conversation/message management, follow-up management,
basic user authentication, and a health endpoint.

## Structure

```text
backend/
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── api/v1/
│   │   ├── auth.py
│   │   ├── auth_dependencies.py
│   │   ├── conversations.py  # conversations and messages
│   │   ├── follow_ups.py
│   │   ├── health.py
│   │   ├── leads.py
│   │   └── users.py
│   ├── core/                 # settings and password/JWT helpers
│   ├── db/                   # SQLAlchemy base, session, and types
│   ├── models/               # the five approved MVP models
│   ├── repositories/
│   ├── schemas/
│   └── services/             # API use cases and authoritative lead scoring
├── scripts/
├── tests/
└── requirements.txt
```

The backend owns validation, business rules, scoring, and database operations.
The existing application tables are `leads`, `conversations`, `messages`,
`follow_ups`, and `users`. The API does not create tables at startup.

Implemented API routes are documented in the root [API Specification](../API%20Specification.md).
Only `GET /api/v1/auth/me` and `GET /api/v1/users` currently require user JWT
authentication. The business endpoints are otherwise unauthenticated; dedicated
service-to-service authentication is not implemented.

## Local development

Use the repository-root `.env.example` as the source for supported settings.
If a root `.env` does not already exist, copy the example and configure a
reachable MySQL database and a valid, non-placeholder JWT secret of at least
32 bytes. The application loads that root `.env`; do not commit it.
The database schema must be provisioned separately. Starting the API does not
run migrations or create tables.

From the repository root in Windows PowerShell:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

On macOS/Linux, activate the environment with
`source .venv/bin/activate` instead. The interactive API documentation is
available at `http://localhost:8000/docs`; the health endpoint is
`GET /api/v1/health`.

The backend tests use isolated SQLite databases. From `backend`, run:

```shell
python -m pytest
```

## n8n and AI settings

The settings `n8n_webhook_url` and `n8n_webhook_secret` are currently unused.
The default webhook URL is only a placeholder; it does not select an approved
webhook path or define an integration contract. Backend-to-n8n dispatch,
service authentication, and Gemini integration are not implemented.

## Development seed data

From `backend`, `python -m scripts.seed_data` is a no-op. To explicitly insert
fictional development records, run `python -m scripts.seed_data --apply`.
Applying is restricted to `APP_ENV=development` and the configured MySQL database
`real_estate_leads`. The script only inserts missing rows in the five approved
tables, marks seeded user accounts inactive, hashes an ephemeral random secret,
and commits all rows in one transaction. It does not create tables or update or
delete existing records.

The verified sample set contains 3 users, 3 leads, 3 conversations, 6 messages,
and 3 follow-ups. Stable seed IDs make subsequent runs insert only missing rows.
