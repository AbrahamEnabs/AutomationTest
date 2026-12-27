"""
Base Connector
--------------

Defines the standard interface that all ReconX data connectors
must implement.

Supported connector types will include:
- SQL Server
- Oracle
- PostgreSQL
- MySQL
- Excel
- CSV
"""

from abc import ABC, abstractmethod
from typing import Any, Iterator, Optional

import polars as pl


class ConnectorError(Exception):
    """
    Base exception for all connector-related errors.
    """
    pass


class ConnectionError(ConnectorError):
    """
    Raised when a connector cannot establish a connection.
    """
    pass


class ExtractionError(ConnectorError):
    """
    Raised when a connector encounters an error during data extraction.
    """
    pass


class BaseConnector(ABC):
    """
    Abstract base class for all ReconX connectors.

    Every connector must implement:
        1. connect()
        2. close()
        3. test_connection()
        4. extract_batches()

    All connectors must return extracted data in Polars DataFrames
    to maintain a consistent data-processing interface.
    """

    def __init__(self, config: dict):
        """
        Initialize the connector.

        Args:
            config: Dictionary containing the connection or file
                    configuration.
        """

        if not isinstance(config, dict):
            raise TypeError("Connector configuration must be a dictionary.")

        self.config = config
        self._connection = None
        self._is_connected = False

    @abstractmethod
    def connect(self) -> None:
        """
        Establish a connection to the data source.

        Database connectors should establish their database
        connections here.

        File connectors should validate and prepare their
        file resources here.
        """
        pass

    @abstractmethod
    def close(self) -> None:
        """
        Close the active connection or release file resources.
        """
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        """
        Verify that the connector can access its data source.

        Returns:
            bool: True if the connection or source is accessible.

        Raises:
            ConnectionError: If the connection test fails.
        """
        pass

    @abstractmethod
    def extract_batches(
        self,
        source: Any,
        batch_size: int = 100_000,
        **kwargs
    ) -> Iterator[pl.DataFrame]:
        """
        Extract records from the data source in batches.

        Args:
            source: Database query, table name, file path,
                    or another source-specific identifier.

            batch_size: Maximum number of records to extract
                        in one batch.

            **kwargs: Additional connector-specific parameters.

        Yields:
            Polars DataFrames containing extracted records.

        Important:
            Extraction batches are strictly for memory management.
            They must never be treated as reconciliation boundaries.
            Records from different batches must remain eligible for
            matching against one another.
        """
        pass

    @property
    def connection(self) -> Optional[Any]:
        """
        Return the active underlying connection.
        """
        return self._connection

    @property
    def is_connected(self) -> bool:
        """
        Return the current connection status.
        """
        return self._is_connected

    def validate_batch_size(self, batch_size: int) -> int:
        """
        Validate the requested extraction batch size.

        Args:
            batch_size: Number of records per extraction batch.

        Returns:
            int: Validated batch size.
        """

        if not isinstance(batch_size, int):
            raise TypeError("Batch size must be an integer.")

        if batch_size <= 0:
            raise ValueError("Batch size must be greater than zero.")

        return batch_size

    def __enter__(self):
        """
        Support Python context management.

        Example:
            with SQLServerConnector(config) as connector:
                ...
        """

        self.connect()
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        """
        Automatically release resources when leaving
        a context manager.
        """

        self.close()

        return False

    def __repr__(self) -> str:
        """
        Return a readable connector representation.
        """

        return (
            f"{self.__class__.__name__}"
            f"(connected={self.is_connected})"
        )