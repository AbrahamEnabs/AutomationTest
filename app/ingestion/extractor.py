"""
ReconX Data Extractor

Coordinates transaction extraction from configured data sources.

Supports:
- SQL Server
- Oracle
- PostgreSQL
- MySQL
- CSV
- Excel

Extraction batches are used for memory management only.
They are not reconciliation boundaries.
"""

import logging
import time

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, Optional

import polars as pl

from app.connectors.base_connector import BaseConnector


logger = logging.getLogger(__name__)


class ExtractionError(Exception):
    """Raised when transaction extraction fails."""
    pass


@dataclass
class ExtractionResult:
    """
    Represents the outcome of a complete extraction operation.
    """

    extraction_id: str

    source_name: str

    started_at: datetime

    completed_at: Optional[datetime] = None

    total_batches: int = 0

    total_records: int = 0

    extraction_status: str = "RUNNING"

    errors: list = field(default_factory=list)

    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def duration_seconds(self) -> Optional[float]:

        if self.completed_at is None:
            return None

        return round(
            (
                self.completed_at - self.started_at
            ).total_seconds(),
            3
        )

    def to_dict(self) -> Dict[str, Any]:

        return {
            "extraction_id": self.extraction_id,
            "source_name": self.source_name,
            "started_at": self.started_at.isoformat(),
            "completed_at": (
                self.completed_at.isoformat()
                if self.completed_at else None
            ),
            "total_batches": self.total_batches,
            "total_records": self.total_records,
            "extraction_status": self.extraction_status,
            "duration_seconds": self.duration_seconds,
            "errors": self.errors,
            "metadata": self.metadata
        }


class Extractor:
    """
    Coordinates extraction from external transaction sources.

    The extractor does not perform reconciliation or matching.

    It yields extracted batches to the ingestion pipeline.
    """

    def __init__(
        self,
        connector: BaseConnector,
        batch_size: int = 100_000,
        source_name: Optional[str] = None,
        continue_on_error: bool = False
    ):

        if not isinstance(connector, BaseConnector):

            raise ExtractionError(
                "A valid BaseConnector implementation is required."
            )

        if batch_size <= 0:

            raise ExtractionError(
                "Batch size must be greater than zero."
            )

        self.connector = connector

        self.batch_size = batch_size

        self.source_name = (
            source_name or connector.__class__.__name__
        )

        self.continue_on_error = continue_on_error

        self.current_result: Optional[ExtractionResult] = None

    def extract(
        self,
        source: str,
        **kwargs
    ) -> Iterator[pl.DataFrame]:
        """
        Extracts transactions in batches.

        Args:
            source:
                SQL query, file path or connector-specific source.

            kwargs:
                Additional connector-specific arguments.

        Yields:
            Polars DataFrames.
        """

        import uuid

        extraction_id = str(uuid.uuid4())

        result = ExtractionResult(
            extraction_id=extraction_id,
            source_name=self.source_name,
            started_at=datetime.now(timezone.utc)
        )

        self.current_result = result

        start_time = time.perf_counter()

        connection_opened_here = False

        try:

            # Establish connection if not already connected.

            if not self.connector.is_connected:

                self.connector.connect()

                connection_opened_here = True

            if not self.connector.test_connection():

                raise ExtractionError(
                    f"Connection test failed for {self.source_name}."
                )

            logger.info(
                "Starting extraction %s from %s",
                extraction_id,
                self.source_name
            )

            # Extract batches from connector.

            for batch_number, batch in enumerate(
                self.connector.extract_batches(
                    source=source,
                    batch_size=self.batch_size,
                    **kwargs
                ),
                start=1
            ):

                if not isinstance(batch, pl.DataFrame):

                    raise ExtractionError(
                        f"Connector returned an invalid batch "
                        f"at batch {batch_number}."
                    )

                result.total_batches += 1

                result.total_records += batch.height

                logger.info(
                    "Extracted batch %s from %s: %s records",
                    batch_number,
                    self.source_name,
                    batch.height
                )

                # Attach extraction metadata.

                batch = batch.with_columns(
                    pl.lit(extraction_id).alias(
                        "_extraction_id"
                    ),
                    pl.lit(self.source_name).alias(
                        "_source_name"
                    ),
                    pl.lit(batch_number).alias(
                        "_batch_number"
                    )
                )

                yield batch

            result.extraction_status = "SUCCESS"

        except Exception as exc:

            result.extraction_status = "FAILED"

            result.errors.append({
                "error": str(exc),
                "error_type": type(exc).__name__
            })

            logger.exception(
                "Extraction failed for source %s",
                self.source_name
            )

            raise ExtractionError(
                f"Extraction failed for {self.source_name}: {str(exc)}"
            ) from exc

        finally:

            result.completed_at = datetime.now(timezone.utc)

            result.metadata["duration_seconds"] = round(
                time.perf_counter() - start_time,
                3
            )

            result.metadata["batch_size"] = self.batch_size

            if connection_opened_here:

                try:

                    self.connector.close()

                except Exception:

                    logger.exception(
                        "Failed to close connector for %s",
                        self.source_name
                    )

            logger.info(
                "Extraction finished. Source=%s, Records=%s, "
                "Batches=%s, Status=%s",
                self.source_name,
                result.total_records,
                result.total_batches,
                result.extraction_status
            )

    def get_extraction_result(self) -> Optional[ExtractionResult]:
        """
        Returns the latest extraction result.
        """

        return self.current_result