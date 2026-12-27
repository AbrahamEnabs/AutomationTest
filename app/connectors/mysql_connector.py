"""
MySQL Connector
---------------

Handles direct connectivity and transaction extraction
from MySQL databases.

Features:
- Database authentication.
- Configurable connection settings.
- Streaming query execution.
- Batch-based extraction.
- Polars DataFrame output.
"""

from typing import Any, Iterator

import pymysql

from pymysql.cursors import SSCursor

import polars as pl

from app.connectors.base_connector import (
    BaseConnector,
    ConnectionError,
    ExtractionError
)


class MySQLConnector(BaseConnector):
    """
    Connector for MySQL databases.

    Configuration example:

    config = {
        "host": "localhost",
        "port": 3306,
        "user": "root",
        "password": "password",
        "database": "bank_transactions",
        "charset": "utf8mb4",
        "connect_timeout": 10
    }
    """

    def __init__(self, config: dict):

        super().__init__(config)

        self.host = config.get("host", "localhost")
        self.port = config.get("port", 3306)
        self.user = config.get("user")
        self.password = config.get("password")
        self.database = config.get("database")

        self.charset = config.get("charset", "utf8mb4")

        self.connect_timeout = config.get(
            "connect_timeout",
            10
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
                    f"MySQL configuration requires '{field}'."
                )

        if not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError(
                "MySQL port must be between 1 and 65535."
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

            self._connection = pymysql.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                charset=self.charset,
                connect_timeout=self.connect_timeout,
                autocommit=True
            )

            self._is_connected = True

        except pymysql.MySQLError as exc:

            self.close()

            raise ConnectionError(
                f"Unable to connect to MySQL database: {exc}"
            ) from exc

    # ==========================================
    # CONNECTION TEST
    # ==========================================

    def test_connection(self) -> bool:

        try:

            if not self.is_connected:
                self.connect()

            with self._connection.cursor() as cursor:

                cursor.execute("SELECT 1")

                result = cursor.fetchone()

                return result is not None

        except Exception:
            return False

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

            cursor = self._connection.cursor(
                SSCursor
            )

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
                f"MySQL extraction failed: {exc}"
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
            f"MySQLConnector("
            f"host='{self.host}', "
            f"database='{self.database}', "
            f"connected={self.is_connected})"
        )