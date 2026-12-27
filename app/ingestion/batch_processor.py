"""
ReconX Batch Processor

Responsible for processing extracted transaction batches.

Important:
Batching is used strictly for extraction and memory management.
It must never be used as a reconciliation boundary.

Transactions extracted in different batches must remain eligible
for matching against transactions from any other batch.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterator, Optional

import polars as pl

from app.ingestion.data_standardizer import DataStandardizer
from app.ingestion.data_validator import DataValidator


class BatchProcessingError(Exception):
    """Raised when batch processing fails."""
    pass


@dataclass
class BatchProcessingResult:
    """
    Represents the result of processing one batch.
    """

    batch_number: int

    total_records: int

    valid_records: int

    invalid_records: int

    processed_data: pl.DataFrame

    invalid_data: pl.DataFrame

    validation_errors: list = field(default_factory=list)

    processing_status: str = "SUCCESS"

    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:

        return {
            "batch_number": self.batch_number,
            "total_records": self.total_records,
            "valid_records": self.valid_records,
            "invalid_records": self.invalid_records,
            "processing_status": self.processing_status,
            "validation_errors": self.validation_errors,
            "metadata": self.metadata
        }


class BatchProcessor:
    """
    Processes extracted transaction data in batches.

    Responsibilities:

    1. Receive extracted batches.
    2. Standardise incoming records.
    3. Validate records.
    4. Separate valid and invalid records.
    5. Track batch processing statistics.
    6. Return processing results for staging.

    The processor does not perform reconciliation.
    """

    def __init__(
        self,
        standardizer: Optional[DataStandardizer] = None,
        validator: Optional[DataValidator] = None,
        strict_mode: bool = False,
        stop_on_error: bool = True,
        error_callback: Optional[Callable] = None
    ):

        self.standardizer = (
            standardizer or DataStandardizer()
        )

        self.validator = (
            validator or DataValidator()
        )

        self.strict_mode = strict_mode

        self.stop_on_error = stop_on_error

        self.error_callback = error_callback

        self.statistics = {
            "total_batches": 0,
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "failed_batches": 0
        }

    def process_batch(
        self,
        data: pl.DataFrame,
        batch_number: int,
        source_name: Optional[str] = None
    ) -> BatchProcessingResult:
        """
        Processes a single extracted batch.
        """

        if not isinstance(data, pl.DataFrame):

            raise BatchProcessingError(
                "Batch data must be a Polars DataFrame."
            )

        if batch_number < 1:

            raise BatchProcessingError(
                "Batch number must be greater than zero."
            )

        try:

            total_records = data.height

            if total_records == 0:

                return BatchProcessingResult(
                    batch_number=batch_number,
                    total_records=0,
                    valid_records=0,
                    invalid_records=0,
                    processed_data=pl.DataFrame(),
                    invalid_data=pl.DataFrame(),
                    processing_status="EMPTY",
                    metadata={
                        "source_name": source_name
                    }
                )

            # STEP 1: Standardise incoming data.

            standardised_data = self.standardizer.standardize(
                data
            )

            # STEP 2: Validate standardised data.

            validation_result = self.validator.validate(
                standardised_data
            )

            valid_data = validation_result.valid_data

            invalid_data = validation_result.invalid_data

            validation_errors = validation_result.errors

            valid_records = valid_data.height

            invalid_records = invalid_data.height

            # STEP 3: Determine processing status.

            if invalid_records == 0:

                status = "SUCCESS"

            elif valid_records > 0:

                status = "PARTIAL_SUCCESS"

            else:

                status = "FAILED"

            # STEP 4: Update statistics.

            self.statistics["total_batches"] += 1

            self.statistics["total_records"] += total_records

            self.statistics["valid_records"] += valid_records

            self.statistics["invalid_records"] += invalid_records

            if status == "FAILED":

                self.statistics["failed_batches"] += 1

            # STEP 5: Prepare result.

            result = BatchProcessingResult(
                batch_number=batch_number,
                total_records=total_records,
                valid_records=valid_records,
                invalid_records=invalid_records,
                processed_data=valid_data,
                invalid_data=invalid_data,
                validation_errors=validation_errors,
                processing_status=status,
                metadata={
                    "source_name": source_name,
                    "standardised_columns": valid_data.columns,
                    "processed_at": None
                }
            )

            return result

        except Exception as exc:

            if self.error_callback:

                self.error_callback(
                    batch_number,
                    exc
                )

            if self.stop_on_error:

                raise BatchProcessingError(
                    f"Failed to process batch {batch_number}: {str(exc)}"
                ) from exc

            self.statistics["failed_batches"] += 1

            return BatchProcessingResult(
                batch_number=batch_number,
                total_records=data.height,
                valid_records=0,
                invalid_records=data.height,
                processed_data=pl.DataFrame(),
                invalid_data=data,
                validation_errors=[
                    {
                        "error": str(exc),
                        "batch_number": batch_number
                    }
                ],
                processing_status="FAILED"
            )

    def process_batches(
        self,
        batches: Iterator[pl.DataFrame],
        source_name: Optional[str] = None
    ) -> Iterator[BatchProcessingResult]:
        """
        Processes multiple extracted batches.

        Each batch is processed independently.

        This method does not compare batches against one another.
        The staging layer is responsible for retaining all processed
        transactions until reconciliation begins.
        """

        if batches is None:

            raise BatchProcessingError(
                "No batches were provided."
            )

        batch_number = 0

        try:

            for batch_number, batch in enumerate(batches, start=1):

                result = self.process_batch(
                    data=batch,
                    batch_number=batch_number,
                    source_name=source_name
                )

                if (
                    self.strict_mode
                    and result.invalid_records > 0
                ):

                    raise BatchProcessingError(
                        f"Batch {batch_number} contains "
                        f"{result.invalid_records} invalid records."
                    )

                yield result

        except BatchProcessingError:

            raise

        except Exception as exc:

            raise BatchProcessingError(
                f"Batch processing failed: {str(exc)}"
            ) from exc

    def reset_statistics(self):
        """
        Resets batch processing statistics.
        """

        self.statistics = {
            "total_batches": 0,
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0,
            "failed_batches": 0
        }

    def get_statistics(self) -> Dict[str, Any]:
        """
        Returns processing statistics.
        """

        return self.statistics.copy()

    def get_success_rate(self) -> float:
        """
        Calculates the percentage of valid records.
        """

        total = self.statistics["total_records"]

        if total == 0:

            return 0.0

        valid = self.statistics["valid_records"]

        return round(
            (valid / total) * 100,
            2
        )