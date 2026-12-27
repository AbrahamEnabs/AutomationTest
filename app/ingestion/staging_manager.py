"""
ReconX Staging Manager

Manages extracted and validated transactions before reconciliation.

Responsibilities:

1. Receive processed transaction batches.
2. Associate records with reconciliation runs.
3. Preserve source and extraction metadata.
4. Store valid and invalid records separately.
5. Track staging statistics.
6. Prevent accidental mixing of reconciliation runs.
7. Retrieve staged transactions.

Important:
Extraction batches are not reconciliation boundaries.

The staging manager must retain all eligible records across
all batches for subsequent reconciliation.
"""

import logging
import threading

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

import polars as pl


logger = logging.getLogger(__name__)


class StagingError(Exception):
    """Raised when staging operations fail."""
    pass


@dataclass
class StagingBatch:
    """
    Represents one staged extraction batch.
    """

    staging_id: str

    reconciliation_id: str

    source_name: str

    extraction_id: str

    batch_number: int

    valid_data: pl.DataFrame

    invalid_data: pl.DataFrame

    staged_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    metadata: Dict[str, Any] = field(
        default_factory=dict
    )

    @property
    def valid_records(self) -> int:

        return self.valid_data.height

    @property
    def invalid_records(self) -> int:

        return self.invalid_data.height

    @property
    def total_records(self) -> int:

        return (
            self.valid_records
            + self.invalid_records
        )


@dataclass
class StagingSession:
    """
    Represents a staging session for one reconciliation run.
    """

    reconciliation_id: str

    status: str = "OPEN"

    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    completed_at: Optional[datetime] = None

    batches: List[StagingBatch] = field(
        default_factory=list
    )

    statistics: Dict[str, int] = field(
        default_factory=lambda: {
            "total_batches": 0,
            "total_records": 0,
            "valid_records": 0,
            "invalid_records": 0
        }
    )


class StagingManager:
    """
    Manages temporary transaction staging.

    This initial implementation uses in-memory storage.

    A persistent repository implementation will replace the
    internal storage mechanism when the database staging layer
    is integrated.
    """

    def __init__(self):

        self.sessions: Dict[str, StagingSession] = {}

        self._lock = threading.RLock()

    def create_session(
        self,
        reconciliation_id: Optional[str] = None
    ) -> StagingSession:
        """
        Creates a staging session.

        A reconciliation ID identifies the complete reconciliation
        operation, not an individual extraction batch.
        """

        reconciliation_id = (
            reconciliation_id or str(uuid4())
        )

        with self._lock:

            if reconciliation_id in self.sessions:

                raise StagingError(
                    f"Staging session already exists: "
                    f"{reconciliation_id}"
                )

            session = StagingSession(
                reconciliation_id=reconciliation_id
            )

            self.sessions[reconciliation_id] = session

            logger.info(
                "Created staging session: %s",
                reconciliation_id
            )

            return session

    def get_session(
        self,
        reconciliation_id: str
    ) -> StagingSession:
        """
        Retrieves an existing staging session.
        """

        with self._lock:

            session = self.sessions.get(
                reconciliation_id
            )

            if session is None:

                raise StagingError(
                    f"Staging session not found: "
                    f"{reconciliation_id}"
                )

            return session

    def stage_batch(
        self,
        reconciliation_id: str,
        source_name: str,
        extraction_id: str,
        batch_number: int,
        valid_data: pl.DataFrame,
        invalid_data: Optional[pl.DataFrame] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> StagingBatch:
        """
        Stores a processed transaction batch.

        Valid and invalid records are retained separately.
        """

        if not isinstance(valid_data, pl.DataFrame):

            raise StagingError(
                "Valid transaction data must be a Polars DataFrame."
            )

        if invalid_data is None:

            invalid_data = pl.DataFrame()

        if not isinstance(invalid_data, pl.DataFrame):

            raise StagingError(
                "Invalid transaction data must be a Polars DataFrame."
            )

        if batch_number < 1:

            raise StagingError(
                "Batch number must be greater than zero."
            )

        if not source_name:

            raise StagingError(
                "Source name is required."
            )

        if not extraction_id:

            raise StagingError(
                "Extraction ID is required."
            )

        with self._lock:

            session = self.get_session(
                reconciliation_id
            )

            if session.status != "OPEN":

                raise StagingError(
                    "Cannot add records to a closed staging session."
                )

            # Prevent accidental duplicate staging.

            duplicate = any(
                batch.extraction_id == extraction_id
                and batch.batch_number == batch_number
                and batch.source_name == source_name
                for batch in session.batches
            )

            if duplicate:

                raise StagingError(
                    "This extraction batch has already been staged."
                )

            staging_batch = StagingBatch(
                staging_id=str(uuid4()),
                reconciliation_id=reconciliation_id,
                source_name=source_name,
                extraction_id=extraction_id,
                batch_number=batch_number,
                valid_data=valid_data,
                invalid_data=invalid_data,
                metadata=metadata or {}
            )

            session.batches.append(
                staging_batch
            )

            # Update statistics.

            session.statistics["total_batches"] += 1

            session.statistics["total_records"] += (
                staging_batch.total_records
            )

            session.statistics["valid_records"] += (
                staging_batch.valid_records
            )

            session.statistics["invalid_records"] += (
                staging_batch.invalid_records
            )

            logger.info(
                "Staged batch %s from %s. "
                "Valid=%s Invalid=%s",
                batch_number,
                source_name,
                staging_batch.valid_records,
                staging_batch.invalid_records
            )

            return staging_batch

    def get_staged_data(
        self,
        reconciliation_id: str,
        source_name: Optional[str] = None,
        include_invalid: bool = False
    ) -> pl.DataFrame:
        """
        Retrieves all staged transactions for a reconciliation run.

        Transactions are collected across ALL extraction batches.

        This is intentional: matching must not be limited to
        corresponding batch numbers.
        """

        with self._lock:

            session = self.get_session(
                reconciliation_id
            )

            frames = []

            for batch in session.batches:

                if (
                    source_name
                    and batch.source_name != source_name
                ):

                    continue

                if include_invalid:

                    frames.append(
                        batch.valid_data
                    )

                    if not batch.invalid_data.is_empty():

                        frames.append(
                            batch.invalid_data
                        )

                else:

                    if not batch.valid_data.is_empty():

                        frames.append(
                            batch.valid_data
                        )

            if not frames:

                return pl.DataFrame()

            try:

                return pl.concat(
                    frames,
                    how="diagonal_relaxed"
                )

            except Exception as exc:

                raise StagingError(
                    f"Unable to retrieve staged data: {str(exc)}"
                ) from exc

    def get_source_names(
        self,
        reconciliation_id: str
    ) -> List[str]:
        """
        Returns the unique sources staged in a session.
        """

        with self._lock:

            session = self.get_session(
                reconciliation_id
            )

            return sorted({
                batch.source_name
                for batch in session.batches
            })

    def get_statistics(
        self,
        reconciliation_id: str
    ) -> Dict[str, Any]:
        """
        Returns staging statistics.
        """

        with self._lock:

            session = self.get_session(
                reconciliation_id
            )

            statistics = session.statistics.copy()

            statistics.update({
                "reconciliation_id": reconciliation_id,
                "status": session.status,
                "source_names": self.get_source_names(
                    reconciliation_id
                )
            })

            return statistics

    def complete_session(
        self,
        reconciliation_id: str
    ) -> StagingSession:
        """
        Marks staging as complete.

        Completion means no more batches can be added.

        It does not mean that reconciliation has been completed.
        """

        with self._lock:

            session = self.get_session(
                reconciliation_id
            )

            if session.status != "OPEN":

                raise StagingError(
                    "Staging session is not open."
                )

            session.status = "COMPLETED"

            session.completed_at = datetime.now(
                timezone.utc
            )

            logger.info(
                "Completed staging session: %s",
                reconciliation_id
            )

            return session

    def fail_session(
        self,
        reconciliation_id: str,
        reason: str
    ) -> StagingSession:
        """
        Marks a staging session as failed.
        """

        with self._lock:

            session = self.get_session(
                reconciliation_id
            )

            session.status = "FAILED"

            session.completed_at = datetime.now(
                timezone.utc
            )

            logger.error(
                "Staging session failed: %s. Reason: %s",
                reconciliation_id,
                reason
            )

            return session

    def clear_session(
        self,
        reconciliation_id: str
    ):
        """
        Removes an in-memory staging session.

        This should only be used for development or cleanup.

        Production implementations must follow an explicit
        retention and audit policy before deleting staged records.
        """

        with self._lock:

            if reconciliation_id not in self.sessions:

                raise StagingError(
                    f"Staging session not found: {reconciliation_id}"
                )

            del self.sessions[reconciliation_id]

            logger.warning(
                "Cleared staging session: %s",
                reconciliation_id
            )

    def list_sessions(self) -> List[Dict[str, Any]]:
        """
        Returns a summary of all staging sessions.
        """

        with self._lock:

            return [
                {
                    "reconciliation_id": session.reconciliation_id,
                    "status": session.status,
                    "created_at": session.created_at.isoformat(),
                    "completed_at": (
                        session.completed_at.isoformat()
                        if session.completed_at else None
                    ),
                    "statistics": session.statistics.copy()
                }
                for session in self.sessions.values()
            ]