from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Sequence, Tuple


class CandidateMatcherError(Exception):
    """Raised when candidate matching fails."""


class CandidateMatcher:
    """
    Identifies potential matching transactions between two data sources.

    Candidate generation uses indexes to reduce unnecessary comparisons.

    Extraction batch numbers are deliberately ignored. A transaction from
    any Source A batch can match a transaction from any Source B batch.
    """

    def __init__(
        self,
        reference_field: str = "reference",
        amount_field: str = "amount",
        currency_field: str = "currency",
        date_field: str = "transaction_date",
        date_tolerance_days: int = 0,
        amount_tolerance: Decimal = Decimal("0.00"),
        case_sensitive: bool = False,
    ):
        if date_tolerance_days < 0:
            raise ValueError("Date tolerance cannot be negative.")

        if amount_tolerance < 0:
            raise ValueError("Amount tolerance cannot be negative.")

        self.reference_field = reference_field
        self.amount_field = amount_field
        self.currency_field = currency_field
        self.date_field = date_field

        self.date_tolerance_days = date_tolerance_days
        self.amount_tolerance = Decimal(str(amount_tolerance))
        self.case_sensitive = case_sensitive

        self._reference_index = defaultdict(list)
        self._amount_currency_index = defaultdict(list)
        self._all_records = []

    # ---------------------------------------------------------
    # NORMALISATION
    # ---------------------------------------------------------

    def _normalise_reference(self, value: Any) -> Optional[str]:
        if value is None:
            return None

        value = str(value).strip()

        if not self.case_sensitive:
            value = value.upper()

        return value or None

    @staticmethod
    def _normalise_amount(value: Any) -> Optional[Decimal]:
        if value is None:
            return None

        try:
            amount = Decimal(str(value))

            if not amount.is_finite():
                return None

            return amount

        except (InvalidOperation, ValueError, TypeError):
            return None

    @staticmethod
    def _normalise_currency(value: Any) -> Optional[str]:
        if value is None:
            return None

        value = str(value).strip().upper()

        return value or None

    @staticmethod
    def _normalise_date(value: Any) -> Optional[date]:
        if value is None:
            return None

        if isinstance(value, datetime):
            return value.date()

        if isinstance(value, date):
            return value

        if isinstance(value, str):
            try:
                return datetime.fromisoformat(
                    value.replace("Z", "+00:00")
                ).date()
            except ValueError:
                try:
                    return date.fromisoformat(value)
                except ValueError:
                    return None

        return None

    # ---------------------------------------------------------
    # INDEX BUILDING
    # ---------------------------------------------------------

    def build_index(self, records: Sequence[Dict[str, Any]]):
        """
        Builds candidate lookup indexes for Source B.

        The indexes are built across the complete supplied dataset,
        not individual extraction batches.
        """

        self.clear()

        for position, record in enumerate(records):

            if not isinstance(record, dict):
                raise CandidateMatcherError(
                    "Every transaction must be a dictionary."
                )

            reference = self._normalise_reference(
                record.get(self.reference_field)
            )

            amount = self._normalise_amount(
                record.get(self.amount_field)
            )

            currency = self._normalise_currency(
                record.get(self.currency_field)
            )

            indexed_record = {
                "position": position,
                "record": record,
                "reference": reference,
                "amount": amount,
                "currency": currency,
                "date": self._normalise_date(
                    record.get(self.date_field)
                ),
            }

            self._all_records.append(indexed_record)

            if reference:
                self._reference_index[reference].append(
                    indexed_record
                )

            if amount is not None and currency:
                self._amount_currency_index[
                    (amount, currency)
                ].append(indexed_record)

        return {
            "records_indexed": len(self._all_records),
            "reference_keys": len(self._reference_index),
            "amount_currency_keys": len(
                self._amount_currency_index
            ),
        }

    # ---------------------------------------------------------
    # CANDIDATE RETRIEVAL
    # ---------------------------------------------------------

    def find_candidates(
        self,
        transaction: Dict[str, Any],
        strategy: str = "REFERENCE",
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        Finds possible matches for a Source A transaction.

        Supported strategies:
        - REFERENCE
        - AMOUNT_CURRENCY
        - COMPOSITE

        Returns candidate records with their matching attributes.
        """

        if limit <= 0:
            raise ValueError("Candidate limit must be positive.")

        reference = self._normalise_reference(
            transaction.get(self.reference_field)
        )

        amount = self._normalise_amount(
            transaction.get(self.amount_field)
        )

        currency = self._normalise_currency(
            transaction.get(self.currency_field)
        )

        transaction_date = self._normalise_date(
            transaction.get(self.date_field)
        )

        strategy = strategy.upper()

        candidates = {}

        if strategy in ("REFERENCE", "COMPOSITE") and reference:
            for candidate in self._reference_index.get(
                reference, []
            ):
                candidates[candidate["position"]] = candidate

        if strategy in ("AMOUNT_CURRENCY", "COMPOSITE"):
            if amount is not None and currency:

                amount_candidates = self._find_amount_candidates(
                    amount,
                    currency,
                )

                for candidate in amount_candidates:
                    candidates[candidate["position"]] = candidate

        ranked_candidates = []

        for candidate in candidates.values():

            score = self._calculate_candidate_score(
                reference,
                amount,
                currency,
                transaction_date,
                candidate,
            )

            if score > 0:
                ranked_candidates.append({
                    "record": candidate["record"],
                    "position": candidate["position"],
                    "score": score,
                    "match_attributes": {
                        "reference_match": (
                            reference is not None
                            and reference == candidate["reference"]
                        ),
                        "amount_match": (
                            amount is not None
                            and candidate["amount"] is not None
                            and abs(amount - candidate["amount"])
                            <= self.amount_tolerance
                        ),
                        "currency_match": (
                            currency is not None
                            and currency == candidate["currency"]
                        ),
                        "date_match": self._dates_match(
                            transaction_date,
                            candidate["date"],
                        ),
                    },
                })

        ranked_candidates.sort(
            key=lambda item: item["score"],
            reverse=True,
        )

        return ranked_candidates[:limit]

    def _find_amount_candidates(
        self,
        amount: Decimal,
        currency: str,
    ) -> List[Dict[str, Any]]:

        results = []

        for (indexed_amount, indexed_currency), records in (
            self._amount_currency_index.items()
        ):

            if indexed_currency != currency:
                continue

            if abs(indexed_amount - amount) <= self.amount_tolerance:
                results.extend(records)

        return results

    # ---------------------------------------------------------
    # CANDIDATE SCORING
    # ---------------------------------------------------------

    def _calculate_candidate_score(
        self,
        reference: Optional[str],
        amount: Optional[Decimal],
        currency: Optional[str],
        transaction_date: Optional[date],
        candidate: Dict[str, Any],
    ) -> float:

        score = 0.0

        if (
            reference is not None
            and reference == candidate["reference"]
        ):
            score += 40

        if (
            amount is not None
            and candidate["amount"] is not None
            and abs(amount - candidate["amount"])
            <= self.amount_tolerance
        ):
            score += 30

        if (
            currency is not None
            and currency == candidate["currency"]
        ):
            score += 15

        if self._dates_match(
            transaction_date,
            candidate["date"],
        ):
            score += 15

        return score

    def _dates_match(
        self,
        source_date: Optional[date],
        candidate_date: Optional[date],
    ) -> bool:

        if source_date is None or candidate_date is None:
            return False

        difference = abs(
            (source_date - candidate_date).days
        )

        return difference <= self.date_tolerance_days

    # ---------------------------------------------------------
    # RESET
    # ---------------------------------------------------------

    def clear(self):
        self._reference_index.clear()
        self._amount_currency_index.clear()
        self._all_records.clear()

    @property
    def indexed_count(self) -> int:
        return len(self._all_records)