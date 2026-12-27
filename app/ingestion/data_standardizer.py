"""
ReconX Data Standardizer

Converts transaction data from different sources into a
consistent internal structure.

The standardizer supports configurable column mappings,
data type conversions, whitespace removal and normalisation.
"""

import re
from decimal import Decimal, InvalidOperation
from datetime import datetime, date
from typing import Any, Dict, List, Optional

import polars as pl


class StandardizationError(Exception):
    """Raised when data standardisation fails."""
    pass


class DataStandardizer:
    """
    Standardises transaction data from different sources.

    Features:

    1. Column name normalisation.
    2. Configurable source-to-standard column mappings.
    3. String cleaning.
    4. Amount normalisation.
    5. Date normalisation.
    6. Currency normalisation.
    7. Reference normalisation.
    8. Configurable date formats.
    """

    DEFAULT_COLUMN_ALIASES = {

        "reference": [
            "reference",
            "transaction_reference",
            "transactionreference",
            "trans_ref",
            "transref",
            "ref",
            "rrn",
            "retrieval_reference_number",
            "retrievalreferencenumber"
        ],

        "transaction_id": [
            "transaction_id",
            "transactionid",
            "trans_id",
            "transid",
            "txn_id",
            "txnid"
        ],

        "amount": [
            "amount",
            "transaction_amount",
            "transactionamount",
            "trans_amt",
            "transamt",
            "settlement_amount",
            "settlementamount"
        ],

        "currency": [
            "currency",
            "currency_code",
            "currencycode",
            "curr",
            "ccy"
        ],

        "transaction_date": [
            "transaction_date",
            "transactiondate",
            "trans_date",
            "transdate",
            "txn_date",
            "txndate",
            "value_date",
            "valuedate"
        ],

        "description": [
            "description",
            "narration",
            "transaction_description",
            "transactiondescription",
            "details",
            "remarks"
        ],

        "account_number": [
            "account_number",
            "accountnumber",
            "account_no",
            "accountno",
            "acct_no",
            "acctno"
        ]
    }

    def __init__(
        self,
        column_mapping: Optional[Dict[str, str]] = None,
        date_formats: Optional[List[str]] = None,
        uppercase_columns: Optional[List[str]] = None,
        lowercase_columns: Optional[List[str]] = None,
        trim_strings: bool = True,
        normalise_amounts: bool = True,
        normalise_dates: bool = True,
        normalise_currency: bool = True,
        normalise_references: bool = True
    ):

        """
        Args:

            column_mapping:
                Maps incoming source column names to ReconX
                standard column names.

                Example:
                {
                    "Trans_Ref": "reference",
                    "Trans_Amt": "amount"
                }

            date_formats:
                Accepted date formats.

            uppercase_columns:
                Columns whose values should be converted to uppercase.

            lowercase_columns:
                Columns whose values should be converted to lowercase.
        """

        self.column_mapping = column_mapping or {}

        self.date_formats = date_formats or [
            "%Y-%m-%d",
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y",
            "%d/%m/%Y %H:%M:%S",
            "%m/%d/%Y",
            "%m/%d/%Y %H:%M:%S",
            "%d-%m-%Y",
            "%d-%m-%Y %H:%M:%S",
            "%Y%m%d"
        ]

        self.uppercase_columns = uppercase_columns or [
            "currency"
        ]

        self.lowercase_columns = lowercase_columns or []

        self.trim_strings = trim_strings

        self.normalise_amounts = normalise_amounts

        self.normalise_dates = normalise_dates

        self.normalise_currency = normalise_currency

        self.normalise_references = normalise_references

    @staticmethod
    def normalise_column_name(column_name: str) -> str:
        """
        Converts column names into a consistent format.
        """

        if not isinstance(column_name, str):

            raise StandardizationError(
                "Column names must be strings."
            )

        name = column_name.strip().lower()

        name = re.sub(
            r"[^a-z0-9]+",
            "_",
            name
        )

        name = re.sub(
            r"_+",
            "_",
            name
        )

        return name.strip("_")

    def _resolve_column_mapping(
        self,
        columns: List[str]
    ) -> Dict[str, str]:
        """
        Resolves incoming column names to standard names.
        """

        resolved_mapping = {}

        normalised_columns = {
            column: self.normalise_column_name(column)
            for column in columns
        }

        aliases = {}

        for standard_name, alias_list in self.DEFAULT_COLUMN_ALIASES.items():

            aliases[standard_name] = set(
                [standard_name] + alias_list
            )

        # Apply automatically detected mappings.

        for original, normalised in normalised_columns.items():

            for standard_name, alias_list in aliases.items():

                if normalised in alias_list:

                    resolved_mapping[original] = standard_name

                    break

                if normalised == standard_name:

                    resolved_mapping[original] = standard_name

                    break

        # Apply explicitly configured mappings.

        explicit_mapping = {}

        for source_column, target_column in self.column_mapping.items():

            if source_column not in columns:

                raise StandardizationError(
                    f"Configured source column '{source_column}' "
                    f"does not exist in the incoming dataset."
                )

            explicit_mapping[source_column] = target_column

        resolved_mapping.update(explicit_mapping)

        # Normalise remaining column names.

        for original, normalised in normalised_columns.items():

            if original not in resolved_mapping:

                resolved_mapping[original] = normalised

        return resolved_mapping

    def _check_duplicate_columns(
        self,
        mapping: Dict[str, str]
    ):
        """
        Prevents multiple source columns from silently mapping
        to the same standard column.
        """

        targets = list(mapping.values())

        duplicates = {
            target
            for target in targets
            if targets.count(target) > 1
        }

        if duplicates:

            raise StandardizationError(
                "Multiple columns map to the same standard field: "
                f"{', '.join(sorted(duplicates))}"
            )

    def _normalise_amount(self, value: Any) -> Any:
        """
        Converts valid monetary values into Decimal.

        Invalid values are preserved so the validator can
        identify and report them.
        """

        if value is None:

            return None

        if isinstance(value, bool):

            return value

        try:

            if isinstance(value, str):

                value = value.strip()

                if not value:

                    return None

                value = value.replace(",", "")

                value = value.replace("₦", "")

                value = value.replace("$", "")

                value = value.replace("£", "")

                value = value.replace("€", "")

            return Decimal(str(value))

        except (InvalidOperation, ValueError, TypeError):

            return value

    def _normalise_date(self, value: Any) -> Any:
        """
        Converts supported date values into Python date objects.

        Unrecognised values are preserved for validation.
        """

        if value is None:

            return None

        if isinstance(value, datetime):

            return value.date()

        if isinstance(value, date):

            return value

        if isinstance(value, str):

            value = value.strip()

            if not value:

                return None

            for date_format in self.date_formats:

                try:

                    return datetime.strptime(
                        value,
                        date_format
                    ).date()

                except ValueError:

                    continue

        return value

    def _normalise_reference(self, value: Any) -> Any:
        """
        Normalises transaction references.

        Leading and trailing whitespace is removed.
        Reference case is standardised to uppercase.

        Internal characters are preserved.
        """

        if value is None:

            return None

        value = str(value).strip()

        if not value:

            return None

        return value.upper()

    def _clean_strings(
        self,
        data: pl.DataFrame
    ) -> pl.DataFrame:
        """
        Removes unnecessary whitespace from string columns.
        """

        if not self.trim_strings:

            return data

        expressions = []

        for column, dtype in zip(
            data.columns,
            data.dtypes
        ):

            if dtype == pl.String:

                expressions.append(
                    pl.col(column).str.strip_chars().alias(column)
                )

        if expressions:

            data = data.with_columns(expressions)

        return data

    def _normalise_values(
        self,
        data: pl.DataFrame
    ) -> pl.DataFrame:
        """
        Normalises configured transaction fields.
        """

        columns = data.columns

        if self.normalise_amounts and "amount" in columns:

            data = data.with_columns(
                pl.col("amount")
                .map_elements(
                    self._normalise_amount,
                    return_dtype=pl.Object,
                    skip_nulls=False
                )
                .alias("amount")
            )

        if self.normalise_dates and "transaction_date" in columns:

            data = data.with_columns(
                pl.col("transaction_date")
                .map_elements(
                    self._normalise_date,
                    return_dtype=pl.Object,
                    skip_nulls=False
                )
                .alias("transaction_date")
            )

        if self.normalise_references and "reference" in columns:

            data = data.with_columns(
                pl.col("reference")
                .map_elements(
                    self._normalise_reference,
                    return_dtype=pl.String,
                    skip_nulls=False
                )
                .alias("reference")
            )

        if self.normalise_currency and "currency" in columns:

            data = data.with_columns(
                pl.col("currency")
                .cast(pl.String, strict=False)
                .str.strip_chars()
                .str.to_uppercase()
                .alias("currency")
            )

        for column in self.uppercase_columns:

            if column in data.columns:

                data = data.with_columns(
                    pl.col(column)
                    .cast(pl.String, strict=False)
                    .str.to_uppercase()
                    .alias(column)
                )

        for column in self.lowercase_columns:

            if column in data.columns:

                data = data.with_columns(
                    pl.col(column)
                    .cast(pl.String, strict=False)
                    .str.to_lowercase()
                    .alias(column)
                )

        return data

    def standardize(
        self,
        data: pl.DataFrame
    ) -> pl.DataFrame:
        """
        Main standardisation method.

        Returns a standardised Polars DataFrame.
        """

        if not isinstance(data, pl.DataFrame):

            raise StandardizationError(
                "Input must be a Polars DataFrame."
            )

        if data.is_empty():

            return data

        try:

            mapping = self._resolve_column_mapping(
                data.columns
            )

            self._check_duplicate_columns(mapping)

            # Rename columns.

            data = data.rename(mapping)

            # Clean string fields.

            data = self._clean_strings(data)

            # Normalise transaction values.

            data = self._normalise_values(data)

            return data

        except StandardizationError:

            raise

        except Exception as exc:

            raise StandardizationError(
                f"Data standardisation failed: {str(exc)}"
            ) from exc

    def standardize_records(
        self,
        records: List[Dict[str, Any]]
    ) -> pl.DataFrame:
        """
        Standardises a list of transaction dictionaries.
        """

        try:

            data = pl.DataFrame(
                records,
                infer_schema_length=None,
                strict=False
            )

            return self.standardize(data)

        except Exception as exc:

            raise StandardizationError(
                f"Record standardisation failed: {str(exc)}"
            ) from exc