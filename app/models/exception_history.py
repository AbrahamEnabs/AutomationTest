"""
ReconX Exception History Model

Maintains a historical record of exception activities
and lifecycle transitions.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    JSON,
    String,
    Text
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.models.base import (
    Base,
    UUIDPrimaryKeyMixin
)


class ExceptionHistory(
    UUIDPrimaryKeyMixin,
    Base
):

    __tablename__ = "exception_history"

    __table_args__ = (
        Index(
            "ix_exception_history_exception_id",
            "exception_id"
        ),
        Index(
            "ix_exception_history_action",
            "action"
        ),
        Index(
            "ix_exception_history_created_at",
            "created_at"
        ),
    )

    # Associated exception.

    exception_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey(
            "exceptions.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    # Lifecycle information.

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    previous_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    new_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    # Activity details.

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    event_data: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    # User or system responsible.

    performed_by: Mapped[str] = mapped_column(
        String(150),
        default="SYSTEM",
        nullable=False
    )

    actor_type: Mapped[str] = mapped_column(
        String(30),
        default="SYSTEM",
        nullable=False
    )

    # Event timestamp.

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationship.

    exception = relationship(
        "Exception",
        back_populates="history",
        lazy="select"
    )

    def __repr__(self):

        return (
            f"<ExceptionHistory("
            f"id={self.id}, "
            f"exception_id={self.exception_id}, "
            f"action={self.action}, "
            f"performed_by={self.performed_by}"
            f")>"
        )