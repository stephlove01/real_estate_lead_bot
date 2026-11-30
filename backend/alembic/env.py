"""Alembic environment using the application's shared SQLAlchemy metadata."""

from pathlib import Path
import sys

backend_directory = str(Path(__file__).resolve().parents[1])
if backend_directory not in sys.path:
    sys.path.insert(0, backend_directory)

from alembic import context

from app.db import Base
from app.db.session import engine
import app.models  # noqa: F401

config = context.config
target_metadata = Base.metadata

approved_tables = {
    "leads",
    "conversations",
    "messages",
    "follow_ups",
    "users",
}
registered_tables = set(target_metadata.tables)
if registered_tables != approved_tables:
    raise RuntimeError(
        "Alembic metadata must contain exactly the five approved MVP tables"
    )


def run_migrations_offline() -> None:
    context.configure(
        url=engine.url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
