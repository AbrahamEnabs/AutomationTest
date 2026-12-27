"""
PostgreSQL Connector
--------------------

Handles direct connectivity and transaction extraction
from PostgreSQL databases.

Features:
- Database authentication.
- Configurable connection settings.
- Server-side cursor extraction.
- Batch-based processing.
- Polars DataFrame output.
"""

from typing import Any, Iterator
from uuid import uuid4

import psycopg2
from psycopg2.extras import RealDictCursor

import polars as pl

from app.connectors.base_connector import (
    BaseConnector,
    ConnectionError,
    ExtractionError
)


class PostgreSQLConnector(BaseConnector):
    """
    Connector for PostgreSQL databases.

    Configuration example:

    config = {
        "host": "localhost",
        "port": 5432,
        "user": "postgres",
        "password": "password",
        "database": "bank_transactions",
        "connect_timeout": 10,
        "sslmode": "prefer"
    }
    """

    def __init__(self, config: dict):

        super().__init__(config)

        self.host = config.get("host", "localhost")
        self.port = config.get("port", 5432)

        self.user = config.get("user")
        self.password = config.get("password")
        self.database = config.get("database")

        self.connect_timeout = config.get(
            "connect_timeout",
            10
        )

        self.sslmode = config.get(
            "sslmode",
            "prefer"
        )

        self._validate_configuration()

    # ==========================================
    # CONFIGURATION VALIDATION
    # ==========================================

    def _validate_configuration(self):

        required_fields = [
            "user",
            "password",
            "database"
        ]

        for field in required_fields:

            if self.config.get(field) is None:
                raise ValueError(
                    f"PostgreSQL configuration requires '{field}'."
                )

        if not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError(
                "PostgreSQL port must be between 1 and 65535."
            )

        if self.connect_timeout <= 0:
            raise ValueError(
                "Connection timeout must be greater than zero."
            )

    # ==========================================
    # CONNECTION
    # ==========================================

    def connect(self):

        if self.is_connected:
            return

        try:

            self._connection = psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                dbname=self.database,
                connect_timeout=self.connect_timeout,
                sslmode=self.sslmode
            )

            self._connection.autocommit = False

            self._is_connected = True

        except psycopg2.Error as exc:

            self.close()

            raise ConnectionError(
                f"Unable to connect to PostgreSQL: {exc}"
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

            cursor.execute("SELECT 1")

            result = cursor.fetchone()

            self._connection.rollback()

            return result is not None

        except Exception:

            if self._connection is not None:
                self._connection.rollback()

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

            cursor_name = f"reconx_cursor_{uuid4().hex}"

            cursor = self._connection.cursor(
                name=cursor_name,
                cursor_factory=RealDictCursor
            )

            cursor.itersize = batch_size

            cursor.execute(source)

            if cursor.description is None:
                raise ExtractionError(
                    "The SQL query did not return a result set."
                )

            while True:

                records = cursor.fetchmany(batch_size)

                if not records:
                    break

                rows = [
                    dict(record)
                    for record in records
                ]

                yield pl.from_dicts(
                    rows,
                    infer_schema_length=None,
                    strict=False
                )

            self._connection.commit()

        except ExtractionError:
            self._connection.rollback()
            raise

        except Exception as exc:

            if self._connection is not None:
                self._connection.rollback()

            raise ExtractionError(
                f"PostgreSQL extraction failed: {exc}"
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

                if not self._connection.closed:
                    self._connection.close()

            finally:

                self._connection = None

        self._is_connected = False

    # ==========================================
    # REPRESENTATION
    # ==========================================

    def __repr__(self):

        return (
            f"PostgreSQLConnector("
            f"host='{self.host}', "
            f"database='{self.database}', "
            f"connected={self.is_connected})"
        )