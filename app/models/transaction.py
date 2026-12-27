from datetime import datetime, date, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    String,
    Integer,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
    JSON,
    Text,
    Boolean,
    Index,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin


class Transaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Represents an individual transaction extracted from a data source.

    Transactions are stored in a standardised structure while preserving
    their original source records.

    The reconciliation engine uses these records to identify matches,
    mismatches, duplicates, and missing transactions.
    """

    __tablename__ = "transactions"

    # ---------------------------------------------------------
    # RECONCILIATION IDENTIFIERS
    # ---------------------------------------------------------

    reconciliation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("reconciliations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    reconciliation_run_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("reconciliation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ---------------------------------------------------------
    # DATA SOURCE IDENTIFIERS
    # ---------------------------------------------------------

    data_source_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    extraction_batch_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("extraction_batches.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ---------------------------------------------------------
    # SOURCE TRANSACTION IDENTIFICATION
    # ---------------------------------------------------------

    external_transaction_id: Mapped[Optional[str]] = mapped_column(
        String(150),
        nullable=True,
        index=True,
    )

    transaction_reference: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        index=True,
    )

    transaction_type: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    # ---------------------------------------------------------
    # FINANCIAL INFORMATION
    # ---------------------------------------------------------

    amount: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 4),
        nullable=True,
        index=True,
    )

    currency: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        index=True,
    )

    transaction_fee: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    net_amount: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    # ---------------------------------------------------------
    # TRANSACTION DATES
    # ---------------------------------------------------------

    transaction_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
        index=True,
    )

    transaction_timestamp: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    settlement_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )

    value_date: Mapped[Optional[date]] = mapped_column(
        Date,
        nullable=True,
    )

    # ---------------------------------------------------------
    # ACCOUNT AND COUNTERPARTY INFORMATION
    # ---------------------------------------------------------

    account_number: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        index=True,
    )

    source_account: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    destination_account: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    counterparty_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    counterparty_reference: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    # ---------------------------------------------------------
    # TRANSACTION DESCRIPTION
    # ---------------------------------------------------------

    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    narration: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------------------------------------------------------
    # STANDARDISATION AND VALIDATION
    # ---------------------------------------------------------

    record_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="VALID",
        index=True,
    )

    validation_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="PENDING",
    )

    validation_errors: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    is_duplicate: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        index=True,
    )

    duplicate_group_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
        index=True,
    )

    # ---------------------------------------------------------
    # MATCHING STATUS
    # ---------------------------------------------------------

    matching_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="UNMATCHED",
        index=True,
    )

    matched_transaction_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        nullable=True,
    )

    # ---------------------------------------------------------
    # DATA LINEAGE
    # ---------------------------------------------------------

    source_record_number: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    source_file_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    source_batch_number: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
    )

    record_fingerprint: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
        index=True,
    )

    # ---------------------------------------------------------
    # ORIGINAL SOURCE RECORD
    # ---------------------------------------------------------

    raw_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    # ---------------------------------------------------------
    # ADDITIONAL INFORMATION
    # ---------------------------------------------------------

    additional_data: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    # ---------------------------------------------------------
    # PROCESSING TIMESTAMPS
    # ---------------------------------------------------------

    extracted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    standardised_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    processed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ---------------------------------------------------------
    # RELATIONSHIPS
    # ---------------------------------------------------------

    reconciliation_run = relationship(
        "ReconciliationRun",
        back_populates="transactions",
    )

    data_source = relationship(
        "DataSource",
    )

    extraction_batch = relationship(
        "ExtractionBatch",
        back_populates="transactions",
    )

    source_a_matches = relationship(
        "MatchedTransaction",
        foreign_keys="MatchedTransaction.source_a_transaction_id",
        back_populates="source_a_transaction",
    )

    source_b_matches = relationship(
        "MatchedTransaction",
        foreign_keys="MatchedTransaction.source_b_transaction_id",
        back_populates="source_b_transaction",
    )

    # ---------------------------------------------------------
    # TABLE CONSTRAINTS AND INDEXES
    # ---------------------------------------------------------

    __table_args__ = (
        UniqueConstraint(
            "reconciliation_run_id",
            "data_source_id",
            "record_fingerprint",
            name="uq_transaction_run_source_fingerprint",
        ),

        Index(
            "ix_transaction_run_source",
            "reconciliation_run_id",
            "data_source_id",
        ),

        Index(
            "ix_transaction_run_reference",
            "reconciliation_run_id",
            "transaction_reference",
        ),

        Index(
            "ix_transaction_run_amount_date",
            "reconciliation_run_id",
            "amount",
            "transaction_date",
        ),

        Index(
            "ix_transaction_run_matching_status",
            "reconciliation_run_id",
            "matching_status",
        ),

        Index(
            "ix_transaction_source_batch",
            "data_source_id",
            "extraction_batch_id",
        ),
    )

    # ---------------------------------------------------------
    # BUSINESS METHODS
    # ---------------------------------------------------------

    def mark_valid(self):
        self.record_status = "VALID"
        self.validation_status = "VALID"
        self.validation_errors = None

    def mark_invalid(self, errors: dict):
        self.record_status = "INVALID"
        self.validation_status = "INVALID"
        self.validation_errors = errors

    def mark_matched(self, matched_transaction_id: str):
        self.matching_status = "MATCHED"
        self.matched_transaction_id = matched_transaction_id
        self.processed_at = datetime.now(timezone.utc)

    def mark_unmatched(self):
        self.matching_status = "UNMATCHED"
        self.matched_transaction_id = None

    def mark_pending(self):
        self.matching_status = "PENDING"

    def mark_duplicate(self, duplicate_group_id: Optional[str] = None):
        self.is_duplicate = True
        self.duplicate_group_id = duplicate_group_id
        self.matching_status = "DUPLICATE"

    def calculate_net_amount(self):
        if self.amount is None:
            return None

        fee = self.transaction_fee or Decimal("0.00")

        self.net_amount = self.amount - fee

        return self.net_amount

    def __repr__(self):
        return (
            f"<Transaction "
            f"id={self.id} "
            f"reference={self.transaction_reference} "
            f"amount={self.amount} "
            f"matching_status={self.matching_status}>"
        )