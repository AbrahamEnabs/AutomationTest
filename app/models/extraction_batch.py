from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    Text,
    Index,
    UniqueConstraint,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin


class ExtractionBatch(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Represents a single batch of transactions extracted from a data source
    during a reconciliation run.

    Batches are used for extraction and memory management only.
    They must not restrict transaction matching to corresponding batch numbers.
    """

    __tablename__ = "extraction_batches"

    # ---------------------------------------------------------
    # RELATIONSHIPS / IDENTIFIERS
    # ---------------------------------------------------------

    reconciliation_run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("reconciliation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    data_source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # ---------------------------------------------------------
    # BATCH IDENTIFICATION
    # ---------------------------------------------------------

    batch_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    extraction_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    source_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # ---------------------------------------------------------
    # BATCH STATUS
    # ---------------------------------------------------------

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="PENDING",
        index=True,
    )

    # ---------------------------------------------------------
    # RECORD COUNTS
    # ---------------------------------------------------------

    records_extracted: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    records_valid: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    records_invalid: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    records_staged: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    # ---------------------------------------------------------
    # EXECUTION DETAILS
    # ---------------------------------------------------------

    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    duration_seconds: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    # ---------------------------------------------------------
    # ERROR HANDLING
    # ---------------------------------------------------------

    error_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------------------------------------------------------
    # ADDITIONAL INFORMATION
    # ---------------------------------------------------------

    checksum: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
    )

    metadata_json: Mapped[Optional[dict]] = mapped_column(
        "metadata",
        nullable=True,
    )

    # ---------------------------------------------------------
    # RELATIONSHIPS
    # ---------------------------------------------------------

    reconciliation_run = relationship(
        "ReconciliationRun",
        back_populates="extraction_batches",
    )

    data_source = relationship(
        "DataSource",
    )

    transactions = relationship(
        "Transaction",
        back_populates="extraction_batch",
        cascade="all, delete-orphan",
    )

    # ---------------------------------------------------------
    # TABLE CONSTRAINTS
    # ---------------------------------------------------------

    __table_args__ = (
        UniqueConstraint(
            "reconciliation_run_id",
            "data_source_id",
            "batch_number",
            name="uq_extraction_batch_run_source_number",
        ),

        CheckConstraint(
            "batch_number > 0",
            name="ck_extraction_batch_positive_number",
        ),

        CheckConstraint(
            "records_extracted >= 0",
            name="ck_extraction_batch_records_extracted",
        ),

        CheckConstraint(
            "records_valid >= 0",
            name="ck_extraction_batch_records_valid",
        ),

        CheckConstraint(
            "records_invalid >= 0",
            name="ck_extraction_batch_records_invalid",
        ),

        Index(
            "ix_extraction_batch_run_status",
            "reconciliation_run_id",
            "status",
        ),
    )

    # ---------------------------------------------------------
    # BUSINESS METHODS
    # ---------------------------------------------------------

    def mark_started(self):
        self.status = "PROCESSING"
        self.started_at = datetime.now(timezone.utc)

    def mark_completed(
        self,
        records_extracted: int,
        records_valid: int,
        records_invalid: int,
        records_staged: int,
    ):
        self.status = "COMPLETED"

        self.records_extracted = records_extracted
        self.records_valid = records_valid
        self.records_invalid = records_invalid
        self.records_staged = records_staged

        self.completed_at = datetime.now(timezone.utc)

        if self.started_at:
            duration = self.completed_at - self.started_at
            self.duration_seconds = int(duration.total_seconds())

    def mark_failed(self, error_message: str):
        self.status = "FAILED"
        self.error_message = error_message
        self.error_count += 1
        self.completed_at = datetime.now(timezone.utc)

    def mark_partial(self, error_message: Optional[str] = None):
        self.status = "PARTIAL"
        self.error_message = error_message
        self.completed_at = datetime.now(timezone.utc)

    def __repr__(self):
        return (
            f"<ExtractionBatch "
            f"id={self.id} "
            f"batch_number={self.batch_number} "
            f"status={self.status}>"
        )