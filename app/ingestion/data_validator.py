"""
ReconX Data Validator

Validates incoming transaction data.

Responsibilities:

1. Validate required columns.
2. Validate required transaction values.
3. Validate monetary amounts.
4. Validate transaction dates.
5. Validate currency values.
6. Detect missing references.
7. Detect duplicate transaction identifiers.
8. Separate valid and invalid records.
9. Generate detailed validation errors.
"""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Set

import polars as pl


class DataValidationError(Exception):
    """Raised when data validation fails."""
    pass


@dataclass
class ValidationResult:
    """
    Stores the results of a validation operation.
    """

    valid_data: pl.DataFrame

    invalid_data: pl.DataFrame

    errors: List[Dict[str, Any]] = field(
        default_factory=list
    )

    total_records: int = 0

    valid_records: int = 0

    invalid_records: int = 0

    is_valid: bool = True

    def to_dict(self) -> Dict[str, Any]:

        return {
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "is_valid": self.is_valid,
            "errors": self.errors
        }


class DataValidator:
    """
    Validates transaction records before staging.

    Required fields are configurable because different
    reconciliation scenarios may require different fields.

    The validator does not assume that every source must
    contain the same transaction columns.
    """

    DEFAULT_REQUIRED_COLUMNS = [
        "reference",
        "amount",
        "transaction_date"
    ]

    def __init__(
        self,
        required_columns: Optional[List[str]] = None,
        amount_column: str = "amount",
        date_column: str = "transaction_date",
        reference_column: str = "reference",
        currency_column: str = "currency",
        transaction_id_column: str = "transaction_id",
        allow_negative_amounts: bool = False,
        allow_zero_amounts: bool = True,
        allow_missing_currency: bool = False,
        allowed_currencies: Optional[Set[str]] = None,
        detect_duplicates: bool = True,
        strict_columns: bool = False
    ):

        """
        Args:

            required_columns:
                Fields that must exist in the dataset.

            allow_negative_amounts:
                Whether negative transaction amounts are accepted.

            allow_zero_amounts:
                Whether zero-value transactions are accepted.

            allow_missing_currency:
                Whether missing currency values are accepted.

            allowed_currencies:
                Optional set of accepted currency codes.

            detect_duplicates:
                Whether duplicate transaction IDs are detected.

            strict_columns:
                Whether unexpected columns should be rejected.
        """

        self.required_columns = (
            required_columns
            if required_columns is not None
            else self.DEFAULT_REQUIRED_COLUMNS.copy()
        )

        self.amount_column = amount_column

        self.date_column = date_column

        self.reference_column = reference_column

        self.currency_column = currency_column

        self.transaction_id_column = transaction_id_column

        self.allow_negative_amounts = allow_negative_amounts

        self.allow_zero_amounts = allow_zero_amounts

        self.allow_missing_currency = allow_missing_currency

        self.allowed_currencies = (
            {currency.upper() for currency in allowed_currencies}
            if allowed_currencies
            else None
        )

        self.detect_duplicates = detect_duplicates

        self.strict_columns = strict_columns

    @staticmethod
    def _is_missing(value: Any) -> bool:
        """
        Determines whether a value is missing.
        """

        if value is None:

            return True

        if isinstance(value, str) and not value.strip():

            return True

        return False

    def _validate_required_columns(
        self,
        data: pl.DataFrame
    ):
        """
        Checks that required columns exist.
        """

        missing_columns = [
            column
            for column in self.required_columns
            if column not in data.columns
        ]

        if missing_columns:

            raise DataValidationError(
                "Required columns are missing: "
                + ", ".join(missing_columns)
            )

    def _validate_strict_columns(
        self,
        data: pl.DataFrame
    ):
        """
        Optional strict column validation.

        This can be used where only approved fields
        are permitted.
        """

        if not self.strict_columns:

            return

        approved_columns = set(
            self.required_columns
            + [
                self.amount_column,
                self.date_column,
                self.reference_column,
                self.currency_column,
                self.transaction_id_column
            ]
        )

        unexpected_columns = [
            column
            for column in data.columns
            if column not in approved_columns
        ]

        if unexpected_columns:

            raise DataValidationError(
                "Unexpected columns detected: "
                + ", ".join(unexpected_columns)
            )

    def _validate_amount(
        self,
        value: Any
    ) -> Optional[str]:
        """
        Validates transaction amounts.
        """

        if self._is_missing(value):

            return "MISSING_AMOUNT"

        if isinstance(value, bool):

            return "INVALID_AMOUNT"

        try:

            amount = Decimal(str(value))

        except (InvalidOperation, ValueError, TypeError):

            return "INVALID_AMOUNT"

        if not amount.is_finite():

            return "INVALID_AMOUNT"

        if not self.allow_negative_amounts and amount < 0:

            return "NEGATIVE_AMOUNT"

        if not self.allow_zero_amounts and amount == 0:

            return "ZERO_AMOUNT"

        return None

    def _validate_date(
        self,
        value: Any
    ) -> Optional[str]:
        """
        Validates transaction dates.
        """

        if self._is_missing(value):

            return "MISSING_TRANSACTION_DATE"

        if isinstance(value, (date, datetime)):

            return None

        return "INVALID_DATE"

    def _validate_reference(
        self,
        value: Any
    ) -> Optional[str]:
        """
        Validates transaction references.
        """

        if self._is_missing(value):

            return "MISSING_REFERENCE"

        return None

    def _validate_currency(
        self,
        value: Any
    ) -> Optional[str]:
        """
        Validates currency codes.
        """

        if self._is_missing(value):

            if self.allow_missing_currency:

                return None

            return "MISSING_CURRENCY"

        currency = str(value).strip().upper()

        if len(currency) != 3:

            return "INVALID_CURRENCY"

        if self.allowed_currencies is not None:

            if currency not in self.allowed_currencies:

                return "UNSUPPORTED_CURRENCY"

        return None

    def _validate_record(
        self,
        record: Dict[str, Any]
    ) -> List[str]:
        """
        Validates one transaction record.
        """

        errors = []

        # Validate transaction reference.

        if self.reference_column in record:

            error = self._validate_reference(
                record[self.reference_column]
            )

            if error:

                errors.append(error)

        # Validate amount.

        if self.amount_column in record:

            error = self._validate_amount(
                record[self.amount_column]
            )

            if error:

                errors.append(error)

        # Validate transaction date.

        if self.date_column in record:

            error = self._validate_date(
                record[self.date_column]
            )

            if error:

                errors.append(error)

        # Validate currency.

        if self.currency_column in record:

            error = self._validate_currency(
                record[self.currency_column]
            )

            if error:

                errors.append(error)

        return errors

    def _detect_duplicate_ids(
        self,
        data: pl.DataFrame
    ) -> Dict[int, str]:
        """
        Identifies duplicate transaction IDs within the
        current dataset.

        Returns row positions and their associated errors.
        """

        duplicate_errors = {}

        if not self.detect_duplicates:

            return duplicate_errors

        if self.transaction_id_column not in data.columns:

            return duplicate_errors

        transaction_ids = data.get_column(
            self.transaction_id_column
        ).to_list()

        seen = set()

        for index, transaction_id in enumerate(transaction_ids):

            if self._is_missing(transaction_id):

                continue

            if transaction_id in seen:

                duplicate_errors[index] = "DUPLICATE_TRANSACTION_ID"

            else:

                seen.add(transaction_id)

        return duplicate_errors

    def validate(
        self,
        data: pl.DataFrame
    ) -> ValidationResult:
        """
        Main validation method.

        Separates valid and invalid transaction records.

        Invalid records are retained with their validation errors.
        """

        if not isinstance(data, pl.DataFrame):

            raise DataValidationError(
                "Input must be a Polars DataFrame."
            )

        if data.is_empty():

            return ValidationResult(
                valid_data=data,
                invalid_data=data,
                total_records=0,
                valid_records=0,
                invalid_records=0,
                is_valid=True
            )

        try:

            # STEP 1: Validate dataset structure.

            self._validate_required_columns(data)

            self._validate_strict_columns(data)

            # STEP 2: Convert records into dictionaries.

            records = data.to_dicts()

            # STEP 3: Identify duplicate IDs.

            duplicate_errors = self._detect_duplicate_ids(
                data
            )

            valid_indices = []

            invalid_indices = []

            validation_errors = []

            # STEP 4: Validate individual records.

            for index, record in enumerate(records):

                errors = self._validate_record(record)

                if index in duplicate_errors:

                    errors.append(
                        duplicate_errors[index]
                    )

                if errors:

                    invalid_indices.append(index)

                    validation_errors.append({
                        "row_number": index + 1,
                        "reference": record.get(
                            self.reference_column
                        ),
                        "transaction_id": record.get(
                            self.transaction_id_column
                        ),
                        "errors": errors
                    })

                else:

                    valid_indices.append(index)

            # STEP 5: Separate valid and invalid records.

            valid_data = data[valid_indices]

            invalid_data = data[invalid_indices]

            total_records = data.height

            valid_records = valid_data.height

            invalid_records = invalid_data.height

            # STEP 6: Attach validation errors to invalid data.

            if invalid_records > 0:

                error_lookup = {
                    item["row_number"] - 1: ", ".join(item["errors"])
                    for item in validation_errors
                }

                invalid_error_values = [
                    error_lookup[index]
                    for index in invalid_indices
                ]

                invalid_data = invalid_data.with_columns(
                    pl.Series(
                        name="_validation_errors",
                        values=invalid_error_values,
                        dtype=pl.String
                    )
                )

            return ValidationResult(
                valid_data=valid_data,
                invalid_data=invalid_data,
                errors=validation_errors,
                total_records=total_records,
                valid_records=valid_records,
                invalid_records=invalid_records,
                is_valid=(invalid_records == 0)
            )

        except DataValidationError:

            raise

        except Exception as exc:

            raise DataValidationError(
                f"Transaction validation failed: {str(exc)}"
            ) from exc

    def validate_records(
        self,
        records: List[Dict[str, Any]]
    ) -> ValidationResult:
        """
        Validates a list of transaction dictionaries.
        """

        try:

            data = pl.DataFrame(
                records,
                infer_schema_length=None,
                strict=False
            )

            return self.validate(data)

        except DataValidationError:

            raise

        except Exception as exc:

            raise DataValidationError(
                f"Record validation failed: {str(exc)}"
            ) from exc