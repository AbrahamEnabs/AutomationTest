from typing import Optional

from sqlalchemy import (
    String,
    Boolean,
    Integer,
    ForeignKey,
    Text,
    JSON,
    Index,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, UUIDPrimaryKeyMixin, TimestampMixin


class Reconciliation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """
    Represents a configured reconciliation process.

    A reconciliation defines the relationship between data sources
    and the rules used to compare their transactions.

    Multiple reconciliation runs can be created under one reconciliation.
    """

    __tablename__ = "reconciliations"

    # ---------------------------------------------------------
    # RECONCILIATION IDENTIFICATION
    # ---------------------------------------------------------

    name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    code: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
    )

    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )

    # ---------------------------------------------------------
    # DATA SOURCE CONFIGURATION
    # ---------------------------------------------------------

    source_a_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    source_b_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("data_sources.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    # ---------------------------------------------------------
    # RECONCILIATION CONFIGURATION
    # ---------------------------------------------------------

    reconciliation_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="TWO_WAY",
    )

    reconciliation_mode: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="STANDARD",
    )

    # ---------------------------------------------------------
    # SCHEDULING
    # ---------------------------------------------------------

    is_scheduled: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    schedule_frequency: Mapped[Optional[str]] = mapped_column(
        String(30),
        nullable=True,
    )

    schedule_expression: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    # ---------------------------------------------------------
    # PROCESSING CONFIGURATION
    # ---------------------------------------------------------

    batch_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=100000,
    )

    allow_reprocessing: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    auto_resolve_exceptions: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    # ---------------------------------------------------------
    # RECONCILIATION WINDOW
    # ---------------------------------------------------------

    reconciliation_window_hours: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=24,
    )

    # ---------------------------------------------------------
    # CONFIGURATION
    # ---------------------------------------------------------

    source_a_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    source_b_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    matching_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    exception_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    additional_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
    )

    # ---------------------------------------------------------
    # STATUS
    # ---------------------------------------------------------

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="ACTIVE",
        index=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    # ---------------------------------------------------------
    # OWNERSHIP
    # ---------------------------------------------------------

    owner: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    department: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
    )

    # ---------------------------------------------------------
    # RELATIONSHIPS
    # ---------------------------------------------------------

    source_a = relationship(
        "DataSource",
        foreign_keys=[source_a_id],
    )

    source_b = relationship(
        "DataSource",
        foreign_keys=[source_b_id],
    )

    runs = relationship(
        "ReconciliationRun",
        back_populates="reconciliation",
        cascade="all, delete-orphan",
    )

    matching_rules = relationship(
        "MatchingRule",
        back_populates="reconciliation",
        cascade="all, delete-orphan",
    )

    matched_transactions = relationship(
        "MatchedTransaction",
        back_populates="reconciliation",
        cascade="all, delete-orphan",
    )

    # ---------------------------------------------------------
    # TABLE CONSTRAINTS
    # ---------------------------------------------------------

    __table_args__ = (
        CheckConstraint(
            "source_a_id != source_b_id",
            name="ck_reconciliation_distinct_sources",
        ),

        CheckConstraint(
            "batch_size > 0",
            name="ck_reconciliation_positive_batch_size",
        ),

        CheckConstraint(
            "reconciliation_window_hours >= 0",
            name="ck_reconciliation_window_hours",
        ),

        Index(
            "ix_reconciliation_sources",
            "source_a_id",
            "source_b_id",
        ),

        Index(
            "ix_reconciliation_status_active",
            "status",
            "is_active",
        ),
    )

    # ---------------------------------------------------------
    # BUSINESS METHODS
    # ---------------------------------------------------------

    def activate(self):
        self.is_active = True
        self.status = "ACTIVE"

    def deactivate(self):
        self.is_active = False
        self.status = "INACTIVE"

    def pause(self):
        self.status = "PAUSED"

    def resume(self):
        self.status = "ACTIVE"
        self.is_active = True

    def __repr__(self):
        return (
            f"<Reconciliation "
            f"id={self.id} "
            f"name={self.name} "
            f"status={self.status}>"
        )