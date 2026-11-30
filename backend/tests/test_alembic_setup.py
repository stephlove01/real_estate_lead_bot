from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from app.db import Base
import app.models


BACKEND_DIR = Path(__file__).resolve().parents[1]
APPROVED_TABLES = {
    "leads",
    "conversations",
    "messages",
    "follow_ups",
    "users",
}


def test_alembic_configuration_loads_without_database_credentials():
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    script_directory = ScriptDirectory.from_config(config)

    assert Path(script_directory.dir).resolve() == (
        BACKEND_DIR / "alembic"
    ).resolve()
    assert config.get_main_option("sqlalchemy.url") == ""


def test_alembic_metadata_contains_only_approved_tables():
    assert set(Base.metadata.tables) == APPROVED_TABLES


def test_initial_revision_is_registered():
    assert (BACKEND_DIR / "alembic" / "env.py").is_file()
    assert (BACKEND_DIR / "alembic" / "script.py.mako").is_file()
    script_directory = ScriptDirectory.from_config(
        Config(str(BACKEND_DIR / "alembic.ini"))
    )
    heads = script_directory.get_heads()

    assert len(heads) == 1
    revision = script_directory.get_revision(heads[0])
    assert revision is not None
    assert revision.down_revision is None
    assert revision.module.revision == heads[0]
