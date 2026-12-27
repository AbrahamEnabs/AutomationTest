from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional


@dataclass
class ReconciliationResults:
    """
    Stores the complete output of a reconciliation execution.
    """

    reconciliation_id: Optional[str] = None

    reconciliation_run_id: Optional[str] = None

    status: str = "PENDING"

    started_at: Optional[datetime] = None

    completed_at: Optional[datetime] = None

    # ---------------------------------------------------------
    # TRANSACTION RESULTS
    # ---------------------------------------------------------

    matched_transactions: List[Dict[str, Any]] = field(
        default_factory=list
    )

    unmatched_source_a: List[Dict[str, Any]] = field(
        default_factory=list
    )

    unmatched_source_b: List[Dict[str, Any]] = field(
        default_factory=list
    )

    potential_matches: List[Dict[str, Any]] = field(
        default_factory=list
    )

    duplicate_transactions: List[Dict[str, Any]] = field(
        default_factory=list
    )

    # ---------------------------------------------------------
    # EXCEPTIONS
    # ---------------------------------------------------------

    exceptions: List[Dict[str, Any]] = field(
        default_factory=list
    )

    # ---------------------------------------------------------
    # PROCESSING STATISTICS
    # ---------------------------------------------------------

    source_a_count: int = 0

    source_b_count: int = 0

    total_transactions: int = 0

    matched_count: int = 0

    unmatched_source_a_count: int = 0

    unmatched_source_b_count: int = 0

    potential_match_count: int = 0

    duplicate_count: int = 0

    exception_count: int = 0

    # ---------------------------------------------------------
    # FINANCIAL TOTALS
    # ---------------------------------------------------------

    source_a_total: Decimal = Decimal("0.00")

    source_b_total: Decimal = Decimal("0.00")

    matched_amount: Decimal = Decimal("0.00")

    unmatched_source_a_amount: Decimal = Decimal("0.00")

    unmatched_source_b_amount: Decimal = Decimal("0.00")

    # ---------------------------------------------------------
    # EXECUTION DETAILS
    # ---------------------------------------------------------

    duration_seconds: float = 0.0

    error_message: Optional[str] = None

    metadata: Dict[str, Any] = field(
        default_factory=dict
    )

    # ---------------------------------------------------------
    # RESULT UPDATES
    # ---------------------------------------------------------

    def calculate_statistics(self):

        self.source_a_count = (
            len(self.matched_transactions)
            + len(self.unmatched_source_a)
            + len(self.potential_matches)
        )

        self.source_b_count = (
            len(self.matched_transactions)
            + len(self.unmatched_source_b)
        )

        self.total_transactions = (
            self.source_a_count + self.source_b_count
        )

        self.matched_count = len(
            self.matched_transactions
        )

        self.unmatched_source_a_count = len(
            self.unmatched_source_a
        )

        self.unmatched_source_b_count = len(
            self.unmatched_source_b
        )

        self.potential_match_count = len(
            self.potential_matches
        )

        self.duplicate_count = len(
            self.duplicate_transactions
        )

        self.exception_count = len(
            self.exceptions
        )

    def calculate_completion_percentage(self):

        if self.total_transactions == 0:
            return 0.0

        processed = (
            self.matched_count
            + self.unmatched_source_a_count
            + self.unmatched_source_b_count
            + self.duplicate_count
        )

        return round(
            (processed / self.total_transactions) * 100,
            2,
        )

    def mark_started(self):

        self.status = "RUNNING"

        self.started_at = datetime.now(timezone.utc)

    def mark_completed(self):

        self.status = "COMPLETED"

        self.completed_at = datetime.now(timezone.utc)

        self.calculate_statistics()

        if self.started_at:
            self.duration_seconds = (
                self.completed_at - self.started_at
            ).total_seconds()

    def mark_failed(self, error_message: str):

        self.status = "FAILED"

        self.error_message = error_message

        self.completed_at = datetime.now(timezone.utc)

        if self.started_at:
            self.duration_seconds = (
                self.completed_at - self.started_at
            ).total_seconds()

    # ---------------------------------------------------------
    # SERIALISATION
    # ---------------------------------------------------------

    @staticmethod
    def _serialise(value):

        if isinstance(value, Decimal):
            return str(value)

        if isinstance(value, datetime):
            return value.isoformat()

        if isinstance(value, dict):
            return {
                key: ReconciliationResults._serialise(item)
                for key, item in value.items()
            }

        if isinstance(value, list):
            return [
                ReconciliationResults._serialise(item)
                for item in value
            ]

        return value

    def to_dict(self):

        return self._serialise({
            "reconciliation_id": self.reconciliation_id,
            "reconciliation_run_id": self.reconciliation_run_id,
            "status": self.status,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "source_a_count": self.source_a_count,
            "source_b_count": self.source_b_count,
            "total_transactions": self.total_transactions,
            "matched_count": self.matched_count,
            "unmatched_source_a_count": self.unmatched_source_a_count,
            "unmatched_source_b_count": self.unmatched_source_b_count,
            "potential_match_count": self.potential_match_count,
            "duplicate_count": self.duplicate_count,
            "exception_count": self.exception_count,
            "source_a_total": self.source_a_total,
            "source_b_total": self.source_b_total,
            "matched_amount": self.matched_amount,
            "unmatched_source_a_amount": self.unmatched_source_a_amount,
            "unmatched_source_b_amount": self.unmatched_source_b_amount,
            "duration_seconds": self.duration_seconds,
            "error_message": self.error_message,
            "matched_transactions": self.matched_transactions,
            "unmatched_source_a": self.unmatched_source_a,
            "unmatched_source_b": self.unmatched_source_b,
            "potential_matches": self.potential_matches,
            "duplicate_transactions": self.duplicate_transactions,
            "exceptions": self.exceptions,
            "metadata": self.metadata,
        })