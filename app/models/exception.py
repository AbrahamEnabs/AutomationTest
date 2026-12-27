"""
ReconX Exception Model

Stores reconciliation exceptions and their lifecycle information.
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
    UUIDPrimaryKeyMixin,
    TimestampMixin
)


class Exception(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base
):

    __tablename__ = "exceptions"

    __table_args__ = (
        Index(
            "ix_exceptions_code",
            "exception_code"
        ),
        Index(
            "ix_exceptions_status",
            "status"
        ),
        Index(
            "ix_exceptions_severity",
            "severity"
        ),
        Index(
            "ix_exceptions_reconciliation",
            "reconciliation_id"
        ),
        Index(
            "ix_exceptions_source_a",
            "source_a_id"
        ),
        Index(
            "ix_exceptions_source_b",
            "source_b_id"
        ),
        Index(
            "ix_exceptions_created_at",
            "created_at"
        ),
    )

    # Reconciliation identification.

    reconciliation_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False
    )

    reconciliation_run_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True
    )

    # Exception classification.

    exception_code: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    severity: Mapped[str] = mapped_column(
        String(30),
        default="MEDIUM",
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="PENDING",
        nullable=False
    )

    # Source identification.

    source_a_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("data_sources.id", ondelete="SET NULL"),
        nullable=True
    )

    source_b_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("data_sources.id", ondelete="SET NULL"),
        nullable=True
    )

    # Transaction identification.

    source_a_transaction_id: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    source_b_transaction_id: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    transaction_reference: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True
    )

    # Transaction details.

    source_a_record: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    source_b_record: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    # Exception details.

    details: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    context_data: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    # Rule information.

    matching_rule_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True
    )

    exception_rule_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True
    )

    # Investigation and ownership.

    assigned_to: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    resolution_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    resolution_reference: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True
    )

    # Lifecycle timestamps.

    detected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    escalated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    # Relationships.

    source_a = relationship(
        "DataSource",
        foreign_keys=[source_a_id],
        lazy="select"
    )

    source_b = relationship(
        "DataSource",
        foreign_keys=[source_b_id],
        lazy="select"
    )

    history = relationship(
        "ExceptionHistory",
        back_populates="exception",
        cascade="all, delete-orphan",
        order_by="ExceptionHistory.created_at",
        lazy="select"
    )

    def mark_resolved(
        self,
        reason: str,
        actor: str = "SYSTEM"
    ):
        """
        Updates the exception as resolved.

        The exception lifecycle engine should validate
        the transition before this method is called.
        """

        self.status = "RESOLVED"

        self.resolution_reason = reason

        self.resolved_at = datetime.now(
            timezone.utc
        )

    def mark_closed(self):
        """
        Closes a resolved or rejected exception.
        """

        self.status = "CLOSED"

        self.closed_at = datetime.now(
            timezone.utc
        )

    def assign(self, user_id: str):
        """
        Assigns the exception to an investigator.
        """

        self.assigned_to = user_id

    def __repr__(self):

        return (
            f"<Exception("
            f"id={self.id}, "
            f"code={self.exception_code}, "
            f"status={self.status}, "
            f"severity={self.severity}"
            f")>"
        )