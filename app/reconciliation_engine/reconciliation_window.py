from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, Optional


class ReconciliationWindowError(Exception):
    """Raised when reconciliation window operations fail."""


@dataclass
class ReconciliationWindow:
    """
    Defines the period within which transactions are eligible
    for reconciliation.

    Also determines when missing transactions can be confirmed
    as exceptions.
    """

    start_date: datetime

    end_date: datetime

    grace_period_hours: int = 24

    auto_close: bool = True

    closed_at: Optional[datetime] = None

    def __post_init__(self):

        if self.start_date.tzinfo is None:
            self.start_date = self.start_date.replace(
                tzinfo=timezone.utc
            )

        if self.end_date.tzinfo is None:
            self.end_date = self.end_date.replace(
                tzinfo=timezone.utc
            )

        if self.end_date < self.start_date:
            raise ReconciliationWindowError(
                "End date cannot be earlier than start date."
            )

        if self.grace_period_hours < 0:
            raise ReconciliationWindowError(
                "Grace period cannot be negative."
            )

        if self.closed_at and self.closed_at.tzinfo is None:
            self.closed_at = self.closed_at.replace(
                tzinfo=timezone.utc
            )

    # ---------------------------------------------------------
    # WINDOW VALIDATION
    # ---------------------------------------------------------

    def contains(self, transaction_date: Any) -> bool:
        """
        Checks whether a transaction date falls inside the window.
        """

        if transaction_date is None:
            return False

        if isinstance(transaction_date, date) and not isinstance(
            transaction_date,
            datetime,
        ):

            transaction_date = datetime.combine(
                transaction_date,
                datetime.min.time(),
                tzinfo=timezone.utc,
            )

        elif isinstance(transaction_date, str):

            try:
                transaction_date = datetime.fromisoformat(
                    transaction_date.replace("Z", "+00:00")
                )
            except ValueError:
                return False

        if not isinstance(transaction_date, datetime):
            return False

        if transaction_date.tzinfo is None:
            transaction_date = transaction_date.replace(
                tzinfo=timezone.utc
            )

        return (
            self.start_date
            <= transaction_date
            <= self.end_date
        )

    # ---------------------------------------------------------
    # WINDOW STATUS
    # ---------------------------------------------------------

    @property
    def grace_period_end(self) -> datetime:

        return self.end_date + timedelta(
            hours=self.grace_period_hours
        )

    def is_expired(
        self,
        current_time: Optional[datetime] = None,
    ) -> bool:

        current_time = current_time or datetime.now(
            timezone.utc
        )

        if current_time.tzinfo is None:
            current_time = current_time.replace(
                tzinfo=timezone.utc
            )

        return current_time >= self.grace_period_end

    def is_closed(
        self,
        current_time: Optional[datetime] = None,
    ) -> bool:

        if self.closed_at is not None:
            return True

        if not self.auto_close:
            return False

        return self.is_expired(current_time)

    # ---------------------------------------------------------
    # WINDOW CONTROL
    # ---------------------------------------------------------

    def close(
        self,
        closed_at: Optional[datetime] = None,
    ):

        self.closed_at = closed_at or datetime.now(
            timezone.utc
        )

        if self.closed_at.tzinfo is None:
            self.closed_at = self.closed_at.replace(
                tzinfo=timezone.utc
            )

    def reopen(self):

        self.closed_at = None

    # ---------------------------------------------------------
    # TRANSACTION ELIGIBILITY
    # ---------------------------------------------------------

    def filter_transactions(self, transactions):

        return [
            transaction
            for transaction in transactions
            if self.contains(
                transaction.get("transaction_date")
            )
        ]

    # ---------------------------------------------------------
    # WINDOW INFORMATION
    # ---------------------------------------------------------

    def get_status(
        self,
        current_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:

        current_time = current_time or datetime.now(
            timezone.utc
        )

        return {
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "grace_period_hours": self.grace_period_hours,
            "grace_period_end": self.grace_period_end.isoformat(),
            "is_closed": self.is_closed(current_time),
            "is_expired": self.is_expired(current_time),
            "closed_at": (
                self.closed_at.isoformat()
                if self.closed_at
                else None
            ),
        }

    def __repr__(self):

        return (
            f"<ReconciliationWindow "
            f"start={self.start_date} "
            f"end={self.end_date} "
            f"closed={self.closed_at is not None}>"
        )