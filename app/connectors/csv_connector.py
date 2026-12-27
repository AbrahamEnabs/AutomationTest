"""
CSV Connector
-------------

Handles the extraction of transaction data from CSV files.

Features:
- CSV file validation.
- Configurable delimiters and encoding.
- Batch-based extraction.
- Polars DataFrame output.
- Error handling.
"""

import csv
import os

from typing import Any, Iterator, Optional

import polars as pl

from app.connectors.base_connector import (
    BaseConnector,
    ConnectionError,
    ExtractionError
)


class CSVConnector(BaseConnector):
    """
    Connector for extracting data from CSV files.

    Configuration example:

    config = {
        "file_path": "data/transactions.csv",
        "encoding": "utf-8",
        "delimiter": ",",
        "quotechar": '"',
        "has_header": True
    }
    """

    def __init__(self, config: dict):
        super().__init__(config)

        self.file_path = config.get("file_path")
        self.encoding = config.get("encoding", "utf-8-sig")
        self.delimiter = config.get("delimiter", ",")
        self.quotechar = config.get("quotechar", '"')
        self.has_header = config.get("has_header", True)

        self._file = None
        self._headers = None

        self._validate_configuration()

    # ==========================================
    # CONFIGURATION VALIDATION
    # ==========================================

    def _validate_configuration(self) -> None:
        """
        Validate the CSV connector configuration.
        """

        if not self.file_path:
            raise ValueError(
                "CSV file path must be provided."
            )

        if not isinstance(self.file_path, str):
            raise TypeError(
                "CSV file path must be a string."
            )

        if not isinstance(self.delimiter, str) or len(self.delimiter) != 1:
            raise ValueError(
                "CSV delimiter must be a single character."
            )

        if not isinstance(self.quotechar, str) or len(self.quotechar) != 1:
            raise ValueError(
                "CSV quote character must be a single character."
            )

        if not isinstance(self.has_header, bool):
            raise TypeError(
                "has_header must be True or False."
            )

    # ==========================================
    # CONNECTION
    # ==========================================

    def connect(self) -> None:
        """
        Open the CSV file and prepare it for extraction.
        """

        if self.is_connected:
            return

        try:
            if not os.path.isfile(self.file_path):
                raise ConnectionError(
                    f"CSV file does not exist: {self.file_path}"
                )

            if not os.access(self.file_path, os.R_OK):
                raise ConnectionError(
                    f"CSV file is not readable: {self.file_path}"
                )

            self._file = open(
                self.file_path,
                mode="r",
                encoding=self.encoding,
                newline=""
            )

            self._validate_file_structure()

            self._file.seek(0)

            self._connection = self._file
            self._is_connected = True

        except ConnectionError:
            self.close()
            raise

        except (OSError, UnicodeError, csv.Error) as exc:
            self.close()

            raise ConnectionError(
                f"Unable to open CSV file: {exc}"
            ) from exc

    # ==========================================
    # FILE STRUCTURE VALIDATION
    # ==========================================

    def _validate_file_structure(self) -> None:
        """
        Validate the CSV file structure.

        Checks:
        - File is not empty.
        - Header exists when required.
        - Column names are not empty.
        - Column names are unique.
        """

        if self._file is None:
            raise ConnectionError(
                "CSV file is not open."
            )

        reader = csv.reader(
            self._file,
            delimiter=self.delimiter,
            quotechar=self.quotechar
        )

        first_row = next(reader, None)

        if first_row is None:
            raise ConnectionError(
                "CSV file is empty."
            )

        if self.has_header:
            headers = [
                column.strip()
                for column in first_row
            ]

            if not headers or any(not column for column in headers):
                raise ConnectionError(
                    "CSV file contains empty column names."
                )

            if len(headers) != len(set(headers)):
                raise ConnectionError(
                    "CSV file contains duplicate column names."
                )

            self._headers = headers

        else:
            self._headers = [
                f"column_{index + 1}"
                for index in range(len(first_row))
            ]

        self._file.seek(0)

    # ==========================================
    # CONNECTION TEST
    # ==========================================

    def test_connection(self) -> bool:
        """
        Test whether the CSV file is accessible.
        """

        try:
            if self.is_connected:
                return True

            self.connect()

            return self.is_connected

        except ConnectionError:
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
        """
        Extract CSV records in manageable batches.

        Args:
            source:
                Optional CSV file path. If omitted, the file path
                supplied during initialization is used.

            batch_size:
                Maximum number of records per batch.

            **kwargs:
                Optional extraction settings.

        Yields:
            Polars DataFrames.
        """

        batch_size = self.validate_batch_size(batch_size)

        if source is not None and source != self.file_path:
            raise ExtractionError(
                "The supplied source differs from the configured "
                "CSV file path. Create a connector for the intended file."
            )

        if not self.is_connected:
            self.connect()

        try:
            self._file.seek(0)

            reader = csv.reader(
                self._file,
                delimiter=self.delimiter,
                quotechar=self.quotechar
            )

            if self.has_header:
                next(reader, None)

            rows = []
            expected_columns = len(self._headers)

            for row_number, row in enumerate(reader, start=2):

                # Skip completely empty rows.
                if not row:
                    continue

                if len(row) != expected_columns:
                    raise ExtractionError(
                        f"Invalid CSV record at row {row_number}. "
                        f"Expected {expected_columns} columns, "
                        f"received {len(row)}."
                    )

                rows.append(dict(zip(self._headers, row)))

                if len(rows) >= batch_size:

                    yield pl.DataFrame(rows)

                    rows.clear()

            # Yield the remaining records.
            if rows:
                yield pl.DataFrame(rows)

        except ExtractionError:
            raise

        except (OSError, UnicodeError, csv.Error, Exception) as exc:
            raise ExtractionError(
                f"CSV extraction failed: {exc}"
            ) from exc

        finally:
            if self._file is not None and not self._file.closed:
                self._file.seek(0)

    # ==========================================
    # CLOSE CONNECTION
    # ==========================================

    def close(self) -> None:
        """
        Close the CSV file and release resources.
        """

        if self._file is not None:
            try:
                if not self._file.closed:
                    self._file.close()

            finally:
                self._file = None

        self._connection = None
        self._is_connected = False

    # ==========================================
    # REPRESENTATION
    # ==========================================

    def __repr__(self) -> str:
        return (
            f"CSVConnector("
            f"file_path='{self.file_path}', "
            f"connected={self.is_connected})"
        )