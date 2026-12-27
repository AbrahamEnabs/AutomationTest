from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    Text,
    JSON,
    Numeric,
    Index,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin


class ReconciliationRun(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Represents an individual execution of a reconciliation.

    Each run contains its own extraction batches, transaction records,
    matched transactions, and reconciliation results.
    """

    __tablename__ = "reconciliation_runs"

    # ---------------------------------------------------------
    # RECONCILIATION IDENTIFIER
    # ---------------------------------------------------------

    reconciliation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("reconciliations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ---------------------------------------------------------
    # RUN IDENTIFICATION
    # ---------------------------------------------------------

    run_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    run_reference: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
    )

    run_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="MANUAL",
    )

    # ---------------------------------------------------------
    # RUN STATUS
    # ---------------------------------------------------------

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="PENDING",
        index=True,
    )

    current_stage: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    progress_percentage: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    # ---------------------------------------------------------
    # RECONCILIATION PERIOD
    # ---------------------------------------------------------

    reconciliation_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
    )

    period_start: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    period_end: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ---------------------------------------------------------
    # EXECUTION TIMESTAMPS
    # ---------------------------------------------------------

    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    failed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    duration_seconds: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    # ---------------------------------------------------------
    # TRANSACTION COUNTS
    # ---------------------------------------------------------

    source_a_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    source_b_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    total_transactions: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    matched_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    unmatched_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    exception_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    pending_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    invalid_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    duplicate_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    # ---------------------------------------------------------
    # FINANCIAL TOTALS
    # ---------------------------------------------------------

    source_a_total: Mapped[Optional[float]] = mapped_column(
        Numeric(24, 4),
        nullable=True,
    )

    source_b_total: Mapped[Optional[float]] = mapped_column(
        Numeric(24, 4),
        nullable=True,
    )

    matched_amount: Mapped[Optional[float]] = mapped_column(
        Numeric(24, 4),
        nullable=True,
    )

    unmatched_amount: Mapped[Optional[float]] = mapped_column(
        Numeric(24, 4),
        nullable=True,
    )

    # ---------------------------------------------------------
    # EXECUTION CONFIGURATION
    # ---------------------------------------------------------

    execution_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    execution_summary: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    # ---------------------------------------------------------
    # ERROR INFORMATION
    # ---------------------------------------------------------

    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    error_details: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    # ---------------------------------------------------------
    # EXECUTION OWNERSHIP
    # ---------------------------------------------------------

    triggered_by: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    worker_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    # ---------------------------------------------------------
    # RECONCILIATION WINDOW
    # ---------------------------------------------------------

    reconciliation_window_closed: Mapped[bool] = mapped_column(
        default=False,
        nullable=False,
    )

    window_closed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ---------------------------------------------------------
    # RELATIONSHIPS
    # ---------------------------------------------------------

    reconciliation = relationship(
        "Reconciliation",
        back_populates="runs",
    )

    extraction_batches = relationship(
        "ExtractionBatch",
        back_populates="reconciliation_run",
        cascade="all, delete-orphan",
    )

    transactions = relationship(
        "Transaction",
        back_populates="reconciliation_run",
        cascade="all, delete-orphan",
    )

    matched_transactions = relationship(
        "MatchedTransaction",
        back_populates="reconciliation_run",
        cascade="all, delete-orphan",
    )

    # ---------------------------------------------------------
    # TABLE CONSTRAINTS
    # ---------------------------------------------------------

    __table_args__ = (
        CheckConstraint(
            "run_number > 0",
            name="ck_reconciliation_run_positive_number",
        ),

        CheckConstraint(
            "progress_percentage >= 0 AND "
            "progress_percentage <= 100",
            name="ck_reconciliation_run_progress",
        ),

        CheckConstraint(
            "source_a_count >= 0 AND source_b_count >= 0",
            name="ck_reconciliation_run_source_counts",
        ),

        Index(
            "ix_reconciliation_run_reconciliation_status",
            "reconciliation_id",
            "status",
        ),

        Index(
            "ix_reconciliation_run_date_status",
            "reconciliation_date",
            "status",
        ),
    )

    # ---------------------------------------------------------
    # BUSINESS METHODS
    # ---------------------------------------------------------

    def mark_started(self):
        self.status = "RUNNING"
        self.started_at = datetime.now(timezone.utc)
        self.current_stage = "INITIALISING"

    def update_progress(self, percentage: int, stage: Optional[str] = None):
        if percentage < 0 or percentage > 100:
            raise ValueError("Progress must be between 0 and 100.")

        self.progress_percentage = percentage

        if stage:
            self.current_stage = stage

    def mark_completed(self):
        self.status = "COMPLETED"
        self.progress_percentage = 100
        self.completed_at = datetime.now(timezone.utc)
        self.current_stage = "COMPLETED"

        if self.started_at:
            duration = self.completed_at - self.started_at
            self.duration_seconds = int(duration.total_seconds())

    def mark_failed(self, error_message: str, error_details=None):
        self.status = "FAILED"
        self.error_message = error_message
        self.error_details = error_details
        self.failed_at = datetime.now(timezone.utc)
        self.current_stage = "FAILED"

        if self.started_at:
            duration = self.failed_at - self.started_at
            self.duration_seconds = int(duration.total_seconds())

    def close_reconciliation_window(self):
        self.reconciliation_window_closed = True
        self.window_closed_at = datetime.now(timezone.utc)

    def __repr__(self):
        return (
            f"<ReconciliationRun "
            f"id={self.id} "
            f"run_reference={self.run_reference} "
            f"status={self.status}>"
        )