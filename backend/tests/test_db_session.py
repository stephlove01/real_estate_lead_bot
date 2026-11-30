import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base
from app.db import session as database_session
from app.models import Lead


class TrackingSession(Session):
    def __init__(self, *args, **kwargs):
        self.closed_by_dependency = False
        super().__init__(*args, **kwargs)

    def close(self):
        self.closed_by_dependency = True
        super().close()


@pytest.fixture
def sqlite_session_factory(monkeypatch):
    engine = create_engine("sqlite+pysqlite:///:memory:")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, class_=TrackingSession, expire_on_commit=False)
    monkeypatch.setattr(database_session, "SessionLocal", factory)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_dependency_commits_successful_request_and_closes_session(
    sqlite_session_factory,
):
    generator = database_session.get_db()
    session = next(generator)
    lead = Lead(name="Committed lead")
    session.add(lead)

    with pytest.raises(StopIteration):
        next(generator)

    assert session.closed_by_dependency
    with Session(sqlite_session_factory) as verification_session:
        assert verification_session.scalar(
            select(Lead).where(Lead.name == "Committed lead")
        ) is not None


def test_dependency_rolls_back_failed_request_and_closes_session(
    sqlite_session_factory,
):
    generator = database_session.get_db()
    session = next(generator)
    session.add(Lead(name="Rolled-back lead"))

    with pytest.raises(RuntimeError, match="request failed"):
        generator.throw(RuntimeError("request failed"))

    assert session.closed_by_dependency
    with Session(sqlite_session_factory) as verification_session:
        assert verification_session.scalar(
            select(Lead).where(Lead.name == "Rolled-back lead")
        ) is None
