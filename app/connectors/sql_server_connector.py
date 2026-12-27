"""
SQL Server Connector
--------------------

Handles direct connectivity and transaction extraction
from Microsoft SQL Server databases.

Features:
- SQL Server authentication.
- Windows authentication.
- Configurable connection settings.
- Batch-based extraction.
- Polars DataFrame output.
"""

from typing import Any, Iterator

import pyodbc

import polars as pl

from app.connectors.base_connector import (
    BaseConnector,
    ConnectionError,
    ExtractionError
)


class SQLServerConnector(BaseConnector):
    """
    Connector for Microsoft SQL Server databases.

    SQL Server authentication configuration:

    config = {
        "server": "localhost",
        "port": 1433,
        "database": "bank_transactions",
        "username": "sa",
        "password": "password",
        "driver": "ODBC Driver 18 for SQL Server",
        "trust_server_certificate": True,
        "connection_timeout": 10
    }

    Windows authentication configuration:

    config = {
        "server": "localhost",
        "database": "bank_transactions",
        "driver": "ODBC Driver 18 for SQL Server",
        "trusted_connection": True
    }
    """

    def __init__(self, config: dict):

        super().__init__(config)

        self.server = config.get("server", "localhost")

        self.port = config.get("port", 1433)

        self.database = config.get("database")

        self.username = config.get("username")
        self.password = config.get("password")

        self.driver = config.get(
            "driver",
            "ODBC Driver 18 for SQL Server"
        )

        self.trusted_connection = config.get(
            "trusted_connection",
            False
        )

        self.trust_server_certificate = config.get(
            "trust_server_certificate",
            False
        )

        self.connection_timeout = config.get(
            "connection_timeout",
            10
        )

        self._validate_configuration()

    # ==========================================
    # CONFIGURATION VALIDATION
    # ==========================================

    def _validate_configuration(self):

        if not self.database:
            raise ValueError(
                "SQL Server database name must be provided."
            )

        if not self.server:
            raise ValueError(
                "SQL Server host must be provided."
            )

        if not isinstance(self.port, int) or not 1 <= self.port <= 65535:
            raise ValueError(
                "SQL Server port must be between 1 and 65535."
            )

        if self.connection_timeout <= 0:
            raise ValueError(
                "Connection timeout must be greater than zero."
            )

        if not self.trusted_connection:

            if self.username is None or self.password is None:
                raise ValueError(
                    "SQL Server username and password are required "
                    "when Windows authentication is disabled."
                )

    # ==========================================
    # CONNECTION STRING
    # ==========================================

    def _build_connection_string(self) -> str:
        """
        Build the SQL Server ODBC connection string.
        """

        connection_parts = [
            f"DRIVER={{{self.driver}}}",
            f"SERVER={self.server},{self.port}",
            f"DATABASE={self.database}"
        ]

        if self.trusted_connection:

            connection_parts.append(
                "Trusted_Connection=yes"
            )

        else:

            connection_parts.extend([
                f"UID={self.username}",
                f"PWD={self.password}"
            ])

        connection_parts.append(
            f"TrustServerCertificate={'yes' if self.trust_server_certificate else 'no'}"
        )

        return ";".join(connection_parts) + ";"

    # ==========================================
    # CONNECTION
    # ==========================================

    def connect(self):

        if self.is_connected:
            return

        try:

            connection_string = self._build_connection_string()

            self._connection = pyodbc.connect(
                connection_string,
                timeout=self.connection_timeout,
                autocommit=False
            )

            self._is_connected = True

        except pyodbc.Error as exc:

            self.close()

            raise ConnectionError(
                f"Unable to connect to SQL Server: {exc}"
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

            cursor = self._connection.cursor()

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
            self._connection.rollback()
            raise

        except Exception as exc:

            if self._connection is not None:
                self._connection.rollback()

            raise ExtractionError(
                f"SQL Server extraction failed: {exc}"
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
            f"SQLServerConnector("
            f"server='{self.server}', "
            f"database='{self.database}', "
            f"connected={self.is_connected})"
        )