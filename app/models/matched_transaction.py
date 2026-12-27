from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    String,
    Numeric,
    DateTime,
    ForeignKey,
    JSON,
    Text,
    Index,
    UniqueConstraint,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin


class MatchedTransaction(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Represents a successful match between a Source A transaction
    and a Source B transaction.

    A transaction should not be assigned to multiple successful matches
    within the same reconciliation run.
    """

    __tablename__ = "matched_transactions"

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
    # TRANSACTION REFERENCES
    # ---------------------------------------------------------

    source_a_transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    source_b_transaction_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("transactions.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # ---------------------------------------------------------
    # MATCHING INFORMATION
    # ---------------------------------------------------------

    match_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="EXACT",
        index=True,
    )

    matching_strategy: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    matching_rule_id: Mapped[Optional[str]] = mapped_column(
        String(36),
        ForeignKey("matching_rules.id", ondelete="SET NULL"),
        nullable=True,
    )

    confidence_score: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(5, 2),
        nullable=True,
    )

    # ---------------------------------------------------------
    # MATCHED VALUES
    # ---------------------------------------------------------

    matched_reference: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
    )

    source_a_amount: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    source_b_amount: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    amount_difference: Mapped[Optional[Decimal]] = mapped_column(
        Numeric(20, 4),
        nullable=True,
    )

    currency: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
    )

    # ---------------------------------------------------------
    # MATCHING RESULT
    # ---------------------------------------------------------

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="MATCHED",
        index=True,
    )

    differences: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    matching_details: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    # ---------------------------------------------------------
    # AUDIT INFORMATION
    # ---------------------------------------------------------

    matched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    matched_by: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        default="SYSTEM",
    )

    notes: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------------------------------------------------------
    # RELATIONSHIPS
    # ---------------------------------------------------------

    reconciliation = relationship(
        "Reconciliation",
        back_populates="matched_transactions",
    )

    reconciliation_run = relationship(
        "ReconciliationRun",
        back_populates="matched_transactions",
    )

    source_a_transaction = relationship(
        "Transaction",
        foreign_keys=[source_a_transaction_id],
        back_populates="source_a_matches",
    )

    source_b_transaction = relationship(
        "Transaction",
        foreign_keys=[source_b_transaction_id],
        back_populates="source_b_matches",
    )

    matching_rule = relationship(
        "MatchingRule",
        back_populates="matched_transactions",
    )

    # ---------------------------------------------------------
    # TABLE CONSTRAINTS
    # ---------------------------------------------------------

    __table_args__ = (
        UniqueConstraint(
            "reconciliation_run_id",
            "source_a_transaction_id",
            name="uq_match_run_source_a_transaction",
        ),

        UniqueConstraint(
            "reconciliation_run_id",
            "source_b_transaction_id",
            name="uq_match_run_source_b_transaction",
        ),

        CheckConstraint(
            "confidence_score IS NULL OR "
            "(confidence_score >= 0 AND confidence_score <= 100)",
            name="ck_matched_transaction_confidence",
        ),

        Index(
            "ix_matched_transaction_run_type",
            "reconciliation_run_id",
            "match_type",
        ),

        Index(
            "ix_matched_transaction_reconciliation_status",
            "reconciliation_id",
            "status",
        ),
    )

    # ---------------------------------------------------------
    # BUSINESS METHODS
    # ---------------------------------------------------------

    def calculate_amount_difference(self):
        if self.source_a_amount is None or self.source_b_amount is None:
            return None

        self.amount_difference = (
            self.source_a_amount - self.source_b_amount
        )

        return self.amount_difference

    def is_exact_match(self):
        return (
            self.source_a_amount == self.source_b_amount
            and self.status == "MATCHED"
        )

    def __repr__(self):
        return (
            f"<MatchedTransaction "
            f"id={self.id} "
            f"run_id={self.reconciliation_run_id} "
            f"status={self.status}>"
        )