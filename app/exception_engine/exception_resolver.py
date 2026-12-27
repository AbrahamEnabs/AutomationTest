from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from app.exception_engine.exception_codes import (
    ExceptionCode,
    ExceptionStatus
)
from app.exception_engine.exception_lifecycle import ExceptionLifecycle


# ======================================================
# EXCEPTION RESOLVER
# ======================================================

class ExceptionResolver:
    """
    Handles exception reprocessing and resolution.

    Responsibilities:
    - Re-evaluate existing exceptions.
    - Identify subsequently received transactions.
    - Resolve missing transaction exceptions.
    - Reassess amount and date mismatches.
    - Identify whether an exception remains unresolved.
    - Generate resolution information.

    Database operations are delegated to services and repositories.
    """

    def __init__(
        self,
        amount_tolerance: Decimal = Decimal("0.00"),
        date_tolerance_days: int = 0,
        lifecycle: Optional[ExceptionLifecycle] = None
    ):

        self.amount_tolerance = Decimal(str(amount_tolerance))

        self.date_tolerance_days = date_tolerance_days

        if self.amount_tolerance < 0:
            raise ValueError("Amount tolerance cannot be negative.")

        if self.date_tolerance_days < 0:
            raise ValueError("Date tolerance cannot be negative.")

        self.lifecycle = lifecycle or ExceptionLifecycle()

    # --------------------------------------------------
    # MAIN RESOLUTION METHOD
    # --------------------------------------------------

    def resolve(
        self,
        exception_record: Dict[str, Any],
        source_a_transactions: Optional[List[Dict[str, Any]]] = None,
        source_b_transactions: Optional[List[Dict[str, Any]]] = None,
        actor: str = "SYSTEM"
    ) -> Dict[str, Any]:

        """
        Re-evaluate an existing exception using newly available
        transaction records.

        Returns a resolution decision.

        This method does not automatically persist the result.
        """

        if not exception_record:
            raise ValueError("Exception record cannot be empty.")

        source_a_transactions = source_a_transactions or []

        source_b_transactions = source_b_transactions or []

        current_status = ExceptionStatus(
            exception_record["status"]
        )

        if current_status in {
            ExceptionStatus.CLOSED,
            ExceptionStatus.REJECTED
        }:
            return self._result(
                exception_record,
                resolved=False,
                message="This exception is not eligible for automatic reprocessing.",
                reason="TERMINAL_STATUS"
            )

        exception_code = ExceptionCode(
            exception_record["exception_code"]
        )

        # --------------------------------------------------
        # 1. MISSING IN SOURCE B
        # --------------------------------------------------

        if exception_code == ExceptionCode.MISSING_IN_SOURCE_B:

            original_transaction = exception_record.get(
                "source_a_transaction"
            )

            if original_transaction is None:
                return self._unresolved(
                    exception_record,
                    "Original Source A transaction is unavailable."
                )

            candidate = self._find_matching_transaction(
                original_transaction,
                source_b_transactions
            )

            if candidate:

                return self._resolved(
                    exception_record,
                    actor,
                    "Previously missing transaction was found in Source B.",
                    {
                        "resolved_source": "B",
                        "matched_transaction": candidate
                    }
                )

            return self._unresolved(
                exception_record,
                "Transaction is still missing from Source B."
            )

        # --------------------------------------------------
        # 2. MISSING IN SOURCE A
        # --------------------------------------------------

        if exception_code == ExceptionCode.MISSING_IN_SOURCE_A:

            original_transaction = exception_record.get(
                "source_b_transaction"
            )

            if original_transaction is None:
                return self._unresolved(
                    exception_record,
                    "Original Source B transaction is unavailable."
                )

            candidate = self._find_matching_transaction(
                original_transaction,
                source_a_transactions
            )

            if candidate:

                return self._resolved(
                    exception_record,
                    actor,
                    "Previously missing transaction was found in Source A.",
                    {
                        "resolved_source": "A",
                        "matched_transaction": candidate
                    }
                )

            return self._unresolved(
                exception_record,
                "Transaction is still missing from Source A."
            )

        # --------------------------------------------------
        # 3. AMOUNT MISMATCH
        # --------------------------------------------------

        if exception_code == ExceptionCode.AMOUNT_MISMATCH:

            source_a = exception_record.get("source_a_transaction")

            source_b = exception_record.get("source_b_transaction")

            if source_a is None or source_b is None:
                return self._unresolved(
                    exception_record,
                    "Transaction records required for amount comparison are unavailable."
                )

            amount_a = self._to_decimal(source_a.get("amount"))

            amount_b = self._to_decimal(source_b.get("amount"))

            if amount_a is None or amount_b is None:
                return self._unresolved(
                    exception_record,
                    "Unable to validate transaction amounts."
                )

            difference = abs(amount_a - amount_b)

            if difference <= self.amount_tolerance:

                return self._resolved(
                    exception_record,
                    actor,
                    "Transaction amount difference is now within the configured tolerance.",
                    {
                        "amount_difference": str(difference)
                    }
                )

            return self._unresolved(
                exception_record,
                "Amount mismatch still exists.",
                {
                    "amount_difference": str(difference)
                }
            )

        # --------------------------------------------------
        # 4. DATE MISMATCH
        # --------------------------------------------------

        if exception_code == ExceptionCode.DATE_MISMATCH:

            source_a = exception_record.get("source_a_transaction")

            source_b = exception_record.get("source_b_transaction")

            if source_a is None or source_b is None:
                return self._unresolved(
                    exception_record,
                    "Transaction records required for date comparison are unavailable."
                )

            date_a = self._to_date(
                source_a.get("transaction_date")
            )

            date_b = self._to_date(
                source_b.get("transaction_date")
            )

            if date_a is None or date_b is None:
                return self._unresolved(
                    exception_record,
                    "Unable to validate transaction dates."
                )

            difference = abs((date_a - date_b).days)

            if difference <= self.date_tolerance_days:

                return self._resolved(
                    exception_record,
                    actor,
                    "Transaction date difference is now within the configured tolerance.",
                    {
                        "date_difference_days": difference
                    }
                )

            return self._unresolved(
                exception_record,
                "Transaction date mismatch still exists.",
                {
                    "date_difference_days": difference
                }
            )

        # --------------------------------------------------
        # 5. DUPLICATE TRANSACTION
        # --------------------------------------------------

        if exception_code == ExceptionCode.DUPLICATE_TRANSACTION:

            return self._unresolved(
                exception_record,
                "Duplicate transactions require duplicate-specific investigation."
            )

        # --------------------------------------------------
        # 6. OTHER EXCEPTIONS
        # --------------------------------------------------

        return self._unresolved(
            exception_record,
            "Automatic resolution is not supported for this exception type."
        )

    # --------------------------------------------------
    # FIND MATCHING TRANSACTION
    # --------------------------------------------------

    def _find_matching_transaction(
        self,
        original: Dict[str, Any],
        candidates: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:

        """
        Find a unique transaction candidate using reference,
        amount and currency.

        Ambiguous candidates are deliberately not resolved
        automatically.
        """

        reference = original.get("reference")

        amount = self._to_decimal(original.get("amount"))

        currency = original.get("currency")

        if reference is None or amount is None:
            return None

        matches = []

        for candidate in candidates:

            candidate_reference = candidate.get("reference")

            candidate_amount = self._to_decimal(
                candidate.get("amount")
            )

            candidate_currency = candidate.get("currency")

            if candidate_reference is None or candidate_amount is None:
                continue

            if str(candidate_reference).strip() != str(reference).strip():
                continue

            if abs(candidate_amount - amount) > self.amount_tolerance:
                continue

            if (
                currency is not None
                and candidate_currency is not None
                and str(currency).upper() != str(candidate_currency).upper()
            ):
                continue

            matches.append(candidate)

        if len(matches) == 1:
            return matches[0]

        return None

    # --------------------------------------------------
    # MARK EXCEPTION AS RESOLVED
    # --------------------------------------------------

    def _resolved(
        self,
        exception_record: Dict[str, Any],
        actor: str,
        reason: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """Generate a resolved exception decision."""

        lifecycle_event = self.lifecycle.transition(
            current_status=ExceptionStatus(
                exception_record["status"]
            ),
            new_status=ExceptionStatus.RESOLVED,
            actor=actor,
            reason=reason,
            metadata=details or {}
        )

        return {

            "exception_id": exception_record.get("exception_id"),

            "resolved": True,

            "new_status": ExceptionStatus.RESOLVED.value,

            "reason": reason,

            "details": details or {},

            "lifecycle_event": lifecycle_event,

            "resolved_at": datetime.now(timezone.utc)
        }

    # --------------------------------------------------
    # MARK EXCEPTION AS UNRESOLVED
    # --------------------------------------------------

    @staticmethod
    def _unresolved(
        exception_record: Dict[str, Any],
        message: str,
        details: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """Generate an unresolved exception decision."""

        return {

            "exception_id": exception_record.get("exception_id"),

            "resolved": False,

            "new_status": exception_record.get("status"),

            "reason": message,

            "details": details or {},

            "lifecycle_event": None,

            "resolved_at": None
        }

    # --------------------------------------------------
    # STANDARD RESULT
    # --------------------------------------------------

    @staticmethod
    def _result(
        exception_record: Dict[str, Any],
        resolved: bool,
        message: str,
        reason: str
    ) -> Dict[str, Any]:

        return {

            "exception_id": exception_record.get("exception_id"),

            "resolved": resolved,

            "new_status": exception_record.get("status"),

            "reason": message,

            "details": {
                "resolution_code": reason
            },

            "lifecycle_event": None,

            "resolved_at": None
        }

    # --------------------------------------------------
    # AMOUNT CONVERSION
    # --------------------------------------------------

    @staticmethod
    def _to_decimal(value: Any) -> Optional[Decimal]:

        if value is None:
            return None

        try:
            result = Decimal(str(value))

            if not result.is_finite():
                return None

            return result

        except (InvalidOperation, ValueError, TypeError):
            return None

    # --------------------------------------------------
    # DATE CONVERSION
    # --------------------------------------------------

    @staticmethod
    def _to_date(value: Any):

        from datetime import date

        if value is None:
            return None

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        try:
            return datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            ).date()

        except (ValueError, TypeError):
            try:
                return date.fromisoformat(str(value))

            except (ValueError, TypeError):
                return None