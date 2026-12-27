from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional

from app.exception_engine.exception_codes import (
    ExceptionCode,
    ExceptionSeverity,
    ExceptionStatus,
    get_exception_description,
    get_exception_severity
)


# ======================================================
# CLASSIFICATION RESULT
# ======================================================

@dataclass
class ClassificationResult:
    """
    Represents the classification result of a transaction.

    Contains:
    - Exception code.
    - Exception description.
    - Severity.
    - Initial lifecycle status.
    - Additional classification details.
    """

    exception_code: ExceptionCode

    description: str

    severity: ExceptionSeverity

    status: ExceptionStatus

    details: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert classification result into a dictionary."""

        return {
            "exception_code": self.exception_code.value,
            "description": self.description,
            "severity": self.severity.value,
            "status": self.status.value,
            "details": self.details or {}
        }


# ======================================================
# EXCEPTION CLASSIFIER
# ======================================================

class ExceptionClassifier:
    """
    Classifies reconciliation exceptions.

    This component is independent of the database,
    API and dashboard layers.
    """

    def __init__(
        self,
        amount_tolerance: Decimal = Decimal("0.00"),
        date_tolerance_days: int = 0
    ):

        self.amount_tolerance = Decimal(str(amount_tolerance))

        self.date_tolerance_days = date_tolerance_days

        if self.amount_tolerance < 0:
            raise ValueError("Amount tolerance cannot be negative.")

        if self.date_tolerance_days < 0:
            raise ValueError("Date tolerance cannot be negative.")

    # --------------------------------------------------
    # MAIN CLASSIFICATION METHOD
    # --------------------------------------------------

    def classify(
        self,
        source_a: Optional[Dict[str, Any]] = None,
        source_b: Optional[Dict[str, Any]] = None,
        reconciliation_window_closed: bool = False,
        duplicate_count: int = 0,
        validation_errors: Optional[List[str]] = None,
        potential_match: bool = False
    ) -> ClassificationResult:

        """
        Classify a transaction reconciliation outcome.

        Args:
            source_a:
                Transaction from Source A.

            source_b:
                Transaction from Source B.

            reconciliation_window_closed:
                Indicates whether the configured reconciliation
                window has closed.

            duplicate_count:
                Number of duplicate occurrences identified.

            validation_errors:
                Data validation errors associated with the records.

            potential_match:
                Indicates whether multiple possible candidates exist.

        Returns:
            ClassificationResult
        """

        validation_errors = validation_errors or []

        # --------------------------------------------------
        # 1. INVALID RECORD
        # --------------------------------------------------

        if validation_errors:
            return self._build_result(
                ExceptionCode.INVALID_RECORD,
                ExceptionStatus.OPEN,
                {
                    "validation_errors": validation_errors
                }
            )

        # --------------------------------------------------
        # 2. DUPLICATE TRANSACTION
        # --------------------------------------------------

        if duplicate_count > 1:
            return self._build_result(
                ExceptionCode.DUPLICATE_TRANSACTION,
                ExceptionStatus.OPEN,
                {
                    "duplicate_count": duplicate_count
                }
            )

        # --------------------------------------------------
        # 3. POTENTIAL MATCH
        # --------------------------------------------------

        if potential_match:
            return self._build_result(
                ExceptionCode.POTENTIAL_MATCH,
                ExceptionStatus.OPEN,
                {
                    "reason": "Multiple possible matching candidates identified."
                }
            )

        # --------------------------------------------------
        # 4. MISSING TRANSACTION
        # --------------------------------------------------

        if source_a is None and source_b is None:
            return self._build_result(
                ExceptionCode.UNCLASSIFIED,
                ExceptionStatus.OPEN,
                {
                    "reason": "No transaction records were supplied."
                }
            )

        if source_a is None:
            status = (
                ExceptionStatus.OPEN
                if reconciliation_window_closed
                else ExceptionStatus.PENDING
            )

            return self._build_result(
                ExceptionCode.MISSING_IN_SOURCE_A,
                status,
                {
                    "source": "B",
                    "missing_from": "A",
                    "reconciliation_window_closed": reconciliation_window_closed
                }
            )

        if source_b is None:
            status = (
                ExceptionStatus.OPEN
                if reconciliation_window_closed
                else ExceptionStatus.PENDING
            )

            return self._build_result(
                ExceptionCode.MISSING_IN_SOURCE_B,
                status,
                {
                    "source": "A",
                    "missing_from": "B",
                    "reconciliation_window_closed": reconciliation_window_closed
                }
            )

        # --------------------------------------------------
        # 5. CURRENCY MISMATCH
        # --------------------------------------------------

        currency_a = source_a.get("currency")
        currency_b = source_b.get("currency")

        if (
            currency_a is not None
            and currency_b is not None
            and str(currency_a).upper() != str(currency_b).upper()
        ):
            return self._build_result(
                ExceptionCode.CURRENCY_MISMATCH,
                ExceptionStatus.OPEN,
                {
                    "source_a_currency": currency_a,
                    "source_b_currency": currency_b
                }
            )

        # --------------------------------------------------
        # 6. AMOUNT MISMATCH
        # --------------------------------------------------

        amount_a = self._to_decimal(source_a.get("amount"))

        amount_b = self._to_decimal(source_b.get("amount"))

        if amount_a is None or amount_b is None:
            return self._build_result(
                ExceptionCode.INVALID_AMOUNT,
                ExceptionStatus.OPEN,
                {
                    "source_a_amount": source_a.get("amount"),
                    "source_b_amount": source_b.get("amount")
                }
            )

        amount_difference = abs(amount_a - amount_b)

        if amount_difference > self.amount_tolerance:
            return self._build_result(
                ExceptionCode.AMOUNT_MISMATCH,
                ExceptionStatus.OPEN,
                {
                    "source_a_amount": str(amount_a),
                    "source_b_amount": str(amount_b),
                    "difference": str(amount_difference),
                    "allowed_tolerance": str(self.amount_tolerance)
                }
            )

        # --------------------------------------------------
        # 7. DATE MISMATCH
        # --------------------------------------------------

        date_a = self._to_date(
            source_a.get("transaction_date")
        )

        date_b = self._to_date(
            source_b.get("transaction_date")
        )

        if date_a is None or date_b is None:
            return self._build_result(
                ExceptionCode.INVALID_DATE,
                ExceptionStatus.OPEN,
                {
                    "source_a_date": str(source_a.get("transaction_date")),
                    "source_b_date": str(source_b.get("transaction_date"))
                }
            )

        date_difference = abs((date_a - date_b).days)

        if date_difference > self.date_tolerance_days:
            return self._build_result(
                ExceptionCode.DATE_MISMATCH,
                ExceptionStatus.OPEN,
                {
                    "source_a_date": date_a.isoformat(),
                    "source_b_date": date_b.isoformat(),
                    "difference_days": date_difference,
                    "allowed_tolerance_days": self.date_tolerance_days
                }
            )

        # --------------------------------------------------
        # 8. REFERENCE MISMATCH
        # --------------------------------------------------

        reference_a = source_a.get("reference")

        reference_b = source_b.get("reference")

        if (
            reference_a is not None
            and reference_b is not None
            and str(reference_a).strip() != str(reference_b).strip()
        ):
            return self._build_result(
                ExceptionCode.REFERENCE_MISMATCH,
                ExceptionStatus.OPEN,
                {
                    "source_a_reference": reference_a,
                    "source_b_reference": reference_b
                }
            )

        # --------------------------------------------------
        # 9. MATCHED TRANSACTION
        # --------------------------------------------------

        return None

    # --------------------------------------------------
    # RESULT BUILDER
    # --------------------------------------------------

    @staticmethod
    def _build_result(
        code: ExceptionCode,
        status: ExceptionStatus,
        details: Optional[Dict[str, Any]] = None
    ) -> ClassificationResult:

        return ClassificationResult(
            exception_code=code,
            description=get_exception_description(code),
            severity=get_exception_severity(code),
            status=status,
            details=details or {}
        )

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
    def _to_date(value: Any) -> Optional[date]:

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