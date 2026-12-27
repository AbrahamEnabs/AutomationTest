"""
ReconX Base Model

Provides shared SQLAlchemy model foundations.

All application models should inherit from Base.
"""

import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    MetaData,
    String
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column
)


# Consistent database naming convention.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s"
}


class Base(DeclarativeBase):
    """
    Base class for all ReconX database models.
    """

    metadata = MetaData(
        naming_convention=NAMING_CONVENTION
    )


class UUIDPrimaryKeyMixin:
    """
    Provides a UUID primary key.

    String storage ensures compatibility across
    PostgreSQL, SQLite and other supported databases.
    """

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        index=True
    )


class TimestampMixin:
    """
    Provides common creation and modification timestamps.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )


def generate_uuid() -> str:
    """
    Generates a UUID string.
    """

    return str(uuid.uuid4())


def utc_now() -> datetime:
    """
    Returns the current UTC datetime.
    """

    return datetime.now(timezone.utc)