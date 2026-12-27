"""
Excel Connector
---------------

Handles the extraction of transaction records from Excel files.

Features:
- XLSX and XLSM file support.
- Worksheet selection.
- Configurable headers.
- Batch-based extraction.
- Polars DataFrame output.
- File and worksheet validation.
"""

import os

from typing import Any, Iterator, Optional

from openpyxl import load_workbook

import polars as pl

from app.connectors.base_connector import (
    BaseConnector,
    ConnectionError,
    ExtractionError
)


class ExcelConnector(BaseConnector):
    """
    Connector for extracting transaction data from Excel files.

    Configuration example:

    config = {
        "file_path": "data/transactions.xlsx",
        "sheet_name": "Transactions",
        "has_header": True,
        "read_only": True,
        "data_only": True
    }
    """

    def __init__(self, config: dict):

        super().__init__(config)

        self.file_path = config.get("file_path")
        self.sheet_name = config.get("sheet_name")
        self.has_header = config.get("has_header", True)
        self.read_only = config.get("read_only", True)
        self.data_only = config.get("data_only", True)

        self._workbook = None
        self._worksheet = None
        self._headers = None

        self._validate_configuration()

    # ==========================================
    # CONFIGURATION VALIDATION
    # ==========================================

    def _validate_configuration(self):

        if not self.file_path:
            raise ValueError(
                "Excel file path must be provided."
            )

        if not isinstance(self.file_path, str):
            raise TypeError(
                "Excel file path must be a string."
            )

        if not self.file_path.lower().endswith((".xlsx", ".xlsm")):
            raise ValueError(
                "Only .xlsx and .xlsm files are supported."
            )

        if not isinstance(self.has_header, bool):
            raise TypeError(
                "has_header must be True or False."
            )

        if not isinstance(self.read_only, bool):
            raise TypeError(
                "read_only must be True or False."
            )

        if not isinstance(self.data_only, bool):
            raise TypeError(
                "data_only must be True or False."
            )

    # ==========================================
    # CONNECTION
    # ==========================================

    def connect(self) -> None:

        if self.is_connected:
            return

        try:

            if not os.path.isfile(self.file_path):
                raise ConnectionError(
                    f"Excel file does not exist: {self.file_path}"
                )

            if not os.access(self.file_path, os.R_OK):
                raise ConnectionError(
                    f"Excel file is not readable: {self.file_path}"
                )

            self._workbook = load_workbook(
                filename=self.file_path,
                read_only=self.read_only,
                data_only=self.data_only
            )

            if not self._workbook.sheetnames:
                raise ConnectionError(
                    "Excel workbook does not contain any worksheets."
                )

            if self.sheet_name:

                if self.sheet_name not in self._workbook.sheetnames:
                    raise ConnectionError(
                        f"Worksheet '{self.sheet_name}' does not exist."
                    )

                self._worksheet = self._workbook[self.sheet_name]

            else:

                self._worksheet = self._workbook[
                    self._workbook.sheetnames[0]
                ]

            self._validate_worksheet()

            self._connection = self._workbook
            self._is_connected = True

        except ConnectionError:
            self.close()
            raise

        except Exception as exc:

            self.close()

            raise ConnectionError(
                f"Unable to open Excel workbook: {exc}"
            ) from exc

    # ==========================================
    # WORKSHEET VALIDATION
    # ==========================================

    def _validate_worksheet(self):

        if self._worksheet is None:
            raise ConnectionError(
                "No worksheet has been selected."
            )

        first_row = next(
            self._worksheet.iter_rows(
                min_row=1,
                max_row=1,
                values_only=True
            ),
            None
        )

        if first_row is None:
            raise ConnectionError(
                "Selected worksheet is empty."
            )

        if self.has_header:

            headers = [
                str(value).strip() if value is not None else ""
                for value in first_row
            ]

            while headers and not headers[-1]:
                headers.pop()

            if not headers:
                raise ConnectionError(
                    "Worksheet does not contain valid column headers."
                )

            if any(not column for column in headers):
                raise ConnectionError(
                    "Worksheet contains empty column headers."
                )

            if len(headers) != len(set(headers)):
                raise ConnectionError(
                    "Worksheet contains duplicate column headers."
                )

            self._headers = headers

        else:

            column_count = len(first_row)

            self._headers = [
                f"column_{index + 1}"
                for index in range(column_count)
            ]

        self._worksheet.reset_dimensions() if self.read_only else None

    # ==========================================
    # CONNECTION TEST
    # ==========================================

    def test_connection(self) -> bool:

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

        batch_size = self.validate_batch_size(batch_size)

        if source is not None and source != self.file_path:
            raise ExtractionError(
                "The supplied source differs from the configured "
                "Excel file path."
            )

        if not self.is_connected:
            self.connect()

        try:

            start_row = 2 if self.has_header else 1

            rows = []

            for row_number, row in enumerate(
                self._worksheet.iter_rows(
                    min_row=start_row,
                    values_only=True
                ),
                start=start_row
            ):

                values = list(row)

                # Remove trailing empty cells.
                while values and values[-1] is None:
                    values.pop()

                # Skip completely empty rows.
                if not values:
                    continue

                expected_columns = len(self._headers)

                if len(values) > expected_columns:
                    raise ExtractionError(
                        f"Invalid Excel record at row {row_number}. "
                        f"Expected at most {expected_columns} columns, "
                        f"received {len(values)}."
                    )

                # Pad rows containing trailing missing values.
                values.extend(
                    [None] * (expected_columns - len(values))
                )

                rows.append(
                    dict(zip(self._headers, values))
                )

                if len(rows) >= batch_size:

                    yield pl.from_dicts(
                        rows,
                        infer_schema_length=None,
                        strict=False
                    )

                    rows.clear()

            if rows:

                yield pl.from_dicts(
                    rows,
                    infer_schema_length=None,
                    strict=False
                )

        except ExtractionError:
            raise

        except Exception as exc:

            raise ExtractionError(
                f"Excel extraction failed: {exc}"
            ) from exc

    # ==========================================
    # CLOSE CONNECTION
    # ==========================================

    def close(self):

        if self._workbook is not None:

            try:
                self._workbook.close()

            finally:
                self._workbook = None
                self._worksheet = None

        self._connection = None
        self._is_connected = False

    # ==========================================
    # REPRESENTATION
    # ==========================================

    def __repr__(self):

        return (
            f"ExcelConnector("
            f"file_path='{self.file_path}', "
            f"sheet_name='{self.sheet_name}', "
            f"connected={self.is_connected})"
        )