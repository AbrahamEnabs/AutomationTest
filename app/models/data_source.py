"""
ReconX Data Source Model

Stores information about configured transaction sources.

Examples:
- SQL Server
- Oracle
- PostgreSQL
- MySQL
- CSV
- Excel
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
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


class DataSource(
    UUIDPrimaryKeyMixin,
    TimestampMixin,
    Base
):

    __tablename__ = "data_sources"

    __table_args__ = (
        Index(
            "ix_data_sources_name",
            "name"
        ),
        Index(
            "ix_data_sources_type",
            "source_type"
        ),
        Index(
            "ix_data_sources_status",
            "status"
        ),
    )

    # Basic identification.

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Source configuration.

    source_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False
    )

    connection_config: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    # Examples:
    # SQL_SERVER, ORACLE, POSTGRESQL, MYSQL,
    # CSV, EXCEL

    source_identifier: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    # Connection and operational settings.

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="INACTIVE",
        nullable=False
    )

    connection_status: Mapped[str] = mapped_column(
        String(30),
        default="NOT_TESTED",
        nullable=False
    )

    last_connection_test: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    last_successful_extraction: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    last_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    # Extraction configuration.

    default_batch_size: Mapped[int] = mapped_column(
        default=100_000,
        nullable=False
    )

    extraction_config: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    # Optional ownership and classification.

    owner: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True
    )

    environment: Mapped[str] = mapped_column(
        String(30),
        default="PRODUCTION",
        nullable=False
    )

    # Relationships.

    audit_logs = relationship(
        "AuditLog",
        primaryjoin=(
            "and_("
            "AuditLog.entity_type == 'DATA_SOURCE', "
            "AuditLog.entity_id == DataSource.id"
            ")"
        ),
        viewonly=True,
        lazy="select"
    )

    def mark_connection_success(self):
        """
        Updates connection status after a successful test.
        """

        self.connection_status = "CONNECTED"

        self.last_connection_test = datetime.now(
            timezone.utc
        )

        self.last_error = None

    def mark_connection_failure(self, error: str):
        """
        Records a failed connection attempt.
        """

        self.connection_status = "FAILED"

        self.last_connection_test = datetime.now(
            timezone.utc
        )

        self.last_error = error

    def mark_extraction_success(self):
        """
        Records a successful extraction.
        """

        self.last_successful_extraction = datetime.now(
            timezone.utc
        )

        self.last_error = None

    def __repr__(self):

        return (
            f"<DataSource("
            f"id={self.id}, "
            f"name={self.name}, "
            f"type={self.source_type}, "
            f"status={self.status}"
            f")>"
        )