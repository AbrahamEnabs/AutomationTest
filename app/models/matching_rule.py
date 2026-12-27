from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    String,
    Integer,
    Boolean,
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


class MatchingRule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Stores configurable transaction matching rules.

    Matching rules determine how transactions from different data sources
    should be compared.

    The reconciliation engine interprets these rules.
    This model only stores the configuration.
    """

    __tablename__ = "matching_rules"

    # ---------------------------------------------------------
    # RECONCILIATION RELATIONSHIP
    # ---------------------------------------------------------

    reconciliation_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("reconciliations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # ---------------------------------------------------------
    # RULE IDENTIFICATION
    # ---------------------------------------------------------

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    code: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------------------------------------------------------
    # RULE CONFIGURATION
    # ---------------------------------------------------------

    rule_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="STANDARD",
    )

    matching_fields: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )

    matching_conditions: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    field_mappings: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    # ---------------------------------------------------------
    # MATCHING TOLERANCES
    # ---------------------------------------------------------

    amount_tolerance: Mapped[Decimal] = mapped_column(
        Numeric(20, 4),
        nullable=False,
        default=Decimal("0.00"),
    )

    date_tolerance_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )

    confidence_threshold: Mapped[Decimal] = mapped_column(
        Numeric(5, 2),
        nullable=False,
        default=Decimal("100.00"),
    )

    # ---------------------------------------------------------
    # RULE PRIORITY AND STATUS
    # ---------------------------------------------------------

    priority: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=100,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    is_default: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    # ---------------------------------------------------------
    # EXECUTION OPTIONS
    # ---------------------------------------------------------

    allow_partial_matching: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    allow_fuzzy_matching: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    case_sensitive: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    trim_whitespace: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    # ---------------------------------------------------------
    # RULE VALIDITY
    # ---------------------------------------------------------

    effective_from: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    effective_until: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ---------------------------------------------------------
    # AUDIT INFORMATION
    # ---------------------------------------------------------

    created_by: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    updated_by: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    # ---------------------------------------------------------
    # ADDITIONAL CONFIGURATION
    # ---------------------------------------------------------

    configuration: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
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
        back_populates="matching_rules",
    )

    matched_transactions = relationship(
        "MatchedTransaction",
        back_populates="matching_rule",
    )

    # ---------------------------------------------------------
    # TABLE CONSTRAINTS
    # ---------------------------------------------------------

    __table_args__ = (
        UniqueConstraint(
            "reconciliation_id",
            "code",
            name="uq_matching_rule_reconciliation_code",
        ),

        CheckConstraint(
            "amount_tolerance >= 0",
            name="ck_matching_rule_amount_tolerance",
        ),

        CheckConstraint(
            "date_tolerance_days >= 0",
            name="ck_matching_rule_date_tolerance",
        ),

        CheckConstraint(
            "confidence_threshold >= 0 AND "
            "confidence_threshold <= 100",
            name="ck_matching_rule_confidence",
        ),

        Index(
            "ix_matching_rule_reconciliation_priority",
            "reconciliation_id",
            "priority",
        ),

        Index(
            "ix_matching_rule_active_default",
            "is_active",
            "is_default",
        ),
    )

    # ---------------------------------------------------------
    # BUSINESS METHODS
    # ---------------------------------------------------------

    def is_valid_at(self, check_time: Optional[datetime] = None):
        check_time = check_time or datetime.now(timezone.utc)

        if not self.is_active:
            return False

        if self.effective_from and check_time < self.effective_from:
            return False

        if self.effective_until and check_time > self.effective_until:
            return False

        return True

    def activate(self):
        self.is_active = True

    def deactivate(self):
        self.is_active = False

    def __repr__(self):
        return (
            f"<MatchingRule "
            f"id={self.id} "
            f"name={self.name} "
            f"priority={self.priority} "
            f"active={self.is_active}>"
        )