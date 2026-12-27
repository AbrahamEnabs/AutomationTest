from collections import defaultdict
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from hashlib import sha256
from typing import Any, Dict, List, Optional, Sequence


class DuplicateDetectionError(Exception):
    """Raised when duplicate detection fails."""


class DuplicateDetector:
    """
    Detects duplicate transactions within a transaction dataset.

    Supports:
    - Exact fingerprint duplicates.
    - Business-key duplicates.
    - Duplicate grouping.
    """

    def __init__(
        self,
        reference_field: str = "reference",
        amount_field: str = "amount",
        currency_field: str = "currency",
        date_field: str = "transaction_date",
        duplicate_fields: Optional[List[str]] = None,
        case_sensitive: bool = False,
    ):

        self.reference_field = reference_field
        self.amount_field = amount_field
        self.currency_field = currency_field
        self.date_field = date_field

        self.duplicate_fields = duplicate_fields or [
            reference_field,
            amount_field,
            currency_field,
            date_field,
        ]

        self.case_sensitive = case_sensitive

    # ---------------------------------------------------------
    # NORMALISATION
    # ---------------------------------------------------------

    def _normalise_value(self, value: Any) -> str:

        if value is None:
            return ""

        if isinstance(value, Decimal):
            return format(value.normalize(), "f")

        if isinstance(value, datetime):
            return value.isoformat()

        if isinstance(value, date):
            return value.isoformat()

        value = str(value).strip()

        if not self.case_sensitive:
            value = value.upper()

        return value

    # ---------------------------------------------------------
    # FINGERPRINT GENERATION
    # ---------------------------------------------------------

    def generate_fingerprint(
        self,
        transaction: Dict[str, Any],
        fields: Optional[List[str]] = None,
    ) -> str:

        fields = fields or self.duplicate_fields

        components = []

        for field in fields:
            components.append(
                self._normalise_value(
                    transaction.get(field)
                )
            )

        raw_value = "|".join(components)

        return sha256(
            raw_value.encode("utf-8")
        ).hexdigest()

    # ---------------------------------------------------------
    # DUPLICATE DETECTION
    # ---------------------------------------------------------

    def detect_duplicates(
        self,
        transactions: Sequence[Dict[str, Any]],
        fields: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Identifies duplicate transactions.

        Returns:
            {
                "total_records": int,
                "unique_records": int,
                "duplicate_records": int,
                "duplicate_groups": list,
                "duplicates": list
            }
        """

        groups = defaultdict(list)

        fingerprints = []

        for position, transaction in enumerate(transactions):

            if not isinstance(transaction, dict):
                raise DuplicateDetectionError(
                    "Each transaction must be a dictionary."
                )

            fingerprint = self.generate_fingerprint(
                transaction,
                fields,
            )

            fingerprints.append(fingerprint)

            groups[fingerprint].append({
                "position": position,
                "transaction": transaction,
            })

        duplicate_groups = []
        duplicate_records = []

        for fingerprint, records in groups.items():

            if len(records) <= 1:
                continue

            duplicate_group = {
                "duplicate_group_id": fingerprint,
                "fingerprint": fingerprint,
                "count": len(records),
                "records": records,
            }

            duplicate_groups.append(duplicate_group)

            for record in records:
                duplicate_records.append({
                    "position": record["position"],
                    "transaction": record["transaction"],
                    "duplicate_group_id": fingerprint,
                    "fingerprint": fingerprint,
                })

        total_records = len(transactions)

        return {
            "total_records": total_records,
            "unique_records": (
                total_records - len(duplicate_records)
            ),
            "duplicate_records": len(duplicate_records),
            "duplicate_groups": duplicate_groups,
            "duplicates": duplicate_records,
        }

    # ---------------------------------------------------------
    # SINGLE RECORD CHECK
    # ---------------------------------------------------------

    def is_duplicate(
        self,
        transaction: Dict[str, Any],
        existing_fingerprints: set,
    ) -> bool:

        fingerprint = self.generate_fingerprint(
            transaction
        )

        return fingerprint in existing_fingerprints