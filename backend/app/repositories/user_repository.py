"""Database operations for user accounts."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User


class DuplicateEmailError(ValueError):
    """Raised when a user email address already exists."""


class UserRepository:
    """Persist and query users within a caller-managed session."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, user: User) -> User:
        if self.get_by_email(user.email) is not None:
            raise DuplicateEmailError("Email address is already registered")

        self._session.add(user)
        try:
            self._session.flush()
        except IntegrityError as exc:
            self._session.rollback()
            if self.get_by_email(user.email) is not None:
                raise DuplicateEmailError(
                    "Email address is already registered"
                ) from exc
            raise
        return user

    def get_by_id(self, user_id: str) -> User | None:
        return self._session.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(
            func.lower(User.email) == email.strip().lower()
        )
        return self._session.scalars(statement).first()

    def list_users(
        self,
        *,
        page: int,
        limit: int,
    ) -> tuple[list[User], int]:
        total = self._session.scalar(select(func.count()).select_from(User)) or 0
        statement = (
            select(User)
            .order_by(User.created_at.desc(), User.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        return list(self._session.scalars(statement).all()), total
