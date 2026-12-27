"""
Oracle Connector
----------------

Handles direct connectivity and transaction extraction
from Oracle databases.

Features:
- Oracle database authentication.
- DSN-based connectivity.
- Host and service-name configuration.
- Batch-based extraction.
- Polars DataFrame output.
"""

from typing import Any, Iterator

import oracledb

import polars as pl

from app.connectors.base_connector import (
    BaseConnector,
    ConnectionError,
    ExtractionError
)


class OracleConnector(BaseConnector):
    """
    Connector for Oracle databases.

    Configuration example:

    config = {
        "user": "bank_user",
        "password": "password",
        "host": "localhost",
        "port": 1521,
        "service_name": "ORCL",
        "connect_timeout": 10
    }

    Alternatively, provide a complete DSN:

    config = {
        "user": "bank_user",
        "password": "password",
        "dsn": "localhost:1521/ORCL"
    }
    """

    def __init__(self, config: dict):

        super().__init__(config)

        self.user = config.get("user")
        self.password = config.get("password")

        self.host = config.get("host", "localhost")
        self.port = config.get("port", 1521)

        self.service_name = config.get("service_name")
        self.dsn = config.get("dsn")

        self.connect_timeout = config.get(
            "connect_timeout",
            10
        )

        self._validate_configuration()

    # ==========================================
    # CONFIGURATION VALIDATION
    # ==========================================

    def _validate_configuration(self):

        if not self.user:
            raise ValueError(
                "Oracle username must be provided."
            )

        if self.password is None:
            raise ValueError(
                "Oracle password must be provided."
            )

        if not self.dsn and not self.service_name:
            raise ValueError(
                "Provide either an Oracle DSN or service name."
            )

        if not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError(
                "Oracle port must be between 1 and 65535."
            )

        if self.connect_timeout <= 0:
            raise ValueError(
                "Connection timeout must be greater than zero."
            )

    # ==========================================
    # DSN GENERATION
    # ==========================================

    def _get_dsn(self) -> str:
        """
        Generate or return the Oracle connection DSN.
        """

        if self.dsn:
            return self.dsn

        return oracledb.makedsn(
            host=self.host,
            port=self.port,
            service_name=self.service_name
        )

    # ==========================================
    # CONNECTION
    # ==========================================

    def connect(self):

        if self.is_connected:
            return

        try:

            dsn = self._get_dsn()

            self._connection = oracledb.connect(
                user=self.user,
                password=self.password,
                dsn=dsn,
                tcp_connect_timeout=self.connect_timeout
            )

            self._is_connected = True

        except oracledb.Error as exc:

            self.close()

            raise ConnectionError(
                f"Unable to connect to Oracle database: {exc}"
            ) from exc

    # ==========================================
    # CONNECTION TEST
    # ==========================================

    def test_connection(self) -> bool:

        cursor = None

        try:

            if not self.is_connected:
                self.connect()

            cursor = self._connection.cursor()

            cursor.execute(
                "SELECT 1 FROM DUAL"
            )

            result = cursor.fetchone()

            return result is not None

        except Exception:
            return False

        finally:

            if cursor is not None:
                cursor.close()

    # ==========================================
    # BATCH EXTRACTION
    # ==========================================

    def extract_batches(
        self,
        source: Any = None,
        batch_size: int = 100_000,
        **kwargs
    ) -> Iterator[pl.DataFrame]:

        batch_size = self.validate_batch_size(batch_size)

        if not source or not isinstance(source, str):
            raise ExtractionError(
                "A valid SQL query must be provided as the source."
            )

        if not self.is_connected:
            self.connect()

        cursor = None

        try:

            cursor = self._connection.cursor()

            # Configure Oracle's internal fetch buffer.
            cursor.arraysize = batch_size

            cursor.execute(source)

            if cursor.description is None:
                raise ExtractionError(
                    "The SQL query did not return a result set."
                )

            columns = [
                description[0]
                for description in cursor.description
            ]

            while True:

                records = cursor.fetchmany(batch_size)

                if not records:
                    break

                rows = [
                    dict(zip(columns, record))
                    for record in records
                ]

                yield pl.from_dicts(
                    rows,
                    infer_schema_length=None,
                    strict=False
                )

        except ExtractionError:
            raise

        except Exception as exc:

            raise ExtractionError(
                f"Oracle extraction failed: {exc}"
            ) from exc

        finally:

            if cursor is not None:
                cursor.close()

    # ==========================================
    # CLOSE CONNECTION
    # ==========================================

    def close(self):

        if self._connection is not None:

            try:
                self._connection.close()

            finally:
                self._connection = None

        self._is_connected = False

    # ==========================================
    # REPRESENTATION
    # ==========================================

    def __repr__(self):

        return (
            f"OracleConnector("
            f"user='{self.user}', "
            f"service_name='{self.service_name}', "
            f"connected={self.is_connected})"
        )