"""
ReconX Audit Log Model

Records significant activities across the ReconX application.

Designed to support traceability, accountability,
investigation and compliance.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Index,
    JSON,
    String,
    Text
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column
)

from app.models.base import (
    Base,
    UUIDPrimaryKeyMixin
)


class AuditLog(
    UUIDPrimaryKeyMixin,
    Base
):

    __tablename__ = "audit_logs"

    __table_args__ = (
        Index(
            "ix_audit_logs_entity",
            "entity_type",
            "entity_id"
        ),
        Index(
            "ix_audit_logs_actor",
            "actor_id"
        ),
        Index(
            "ix_audit_logs_action",
            "action"
        ),
        Index(
            "ix_audit_logs_created_at",
            "created_at"
        ),
    )

    # Activity identification.

    action: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Entity information.

    entity_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    entity_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False
    )

    # User or system responsible.

    actor_id: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    actor_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    actor_type: Mapped[str] = mapped_column(
        String(30),
        default="USER",
        nullable=False
    )

    # Change tracking.

    old_values: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    new_values: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True
    )

    # Additional activity information.

    event_data: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    # Request information.

    ip_address: Mapped[str | None] = mapped_column(
        String(45),
        nullable=True
    )

    user_agent: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    request_id: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    # Event timestamp.

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    def __repr__(self):

        return (
            f"<AuditLog("
            f"id={self.id}, "
            f"action={self.action}, "
            f"entity_type={self.entity_type}, "
            f"entity_id={self.entity_id}"
            f")>"
        )