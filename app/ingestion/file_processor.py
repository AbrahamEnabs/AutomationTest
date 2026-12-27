"""
ReconX File Processor

Handles transaction file processing.

Supported formats:
- CSV
- XLSX
- XLSM

Uses existing file connectors to extract data in batches.
"""

import logging

from pathlib import Path
from typing import Any, Dict, Iterator, Optional

import polars as pl

from app.connectors.csv_connector import CSVConnector
from app.connectors.excel_connector import ExcelConnector


logger = logging.getLogger(__name__)


class FileProcessingError(Exception):
    """Raised when file processing fails."""
    pass


class FileProcessor:
    """
    Processes uploaded transaction files.

    Responsibilities:

    1. Validate file existence.
    2. Identify file format.
    3. Select the appropriate connector.
    4. Extract transactions in batches.
    5. Track file metadata.
    """

    SUPPORTED_EXTENSIONS = {
        ".csv",
        ".xlsx",
        ".xlsm"
    }

    def __init__(
        self,
        batch_size: int = 100_000,
        encoding: str = "utf-8-sig",
        delimiter: str = ",",
        has_header: bool = True
    ):

        if batch_size <= 0:

            raise FileProcessingError(
                "Batch size must be greater than zero."
            )

        self.batch_size = batch_size

        self.encoding = encoding

        self.delimiter = delimiter

        self.has_header = has_header

        self.current_file: Optional[Path] = None

        self.file_metadata: Dict[str, Any] = {}

    def validate_file(
        self,
        file_path: str
    ) -> Path:
        """
        Validates uploaded file existence and extension.
        """

        path = Path(file_path)

        if not path.exists():

            raise FileProcessingError(
                f"File does not exist: {file_path}"
            )

        if not path.is_file():

            raise FileProcessingError(
                f"Provided path is not a file: {file_path}"
            )

        if path.suffix.lower() not in self.SUPPORTED_EXTENSIONS:

            raise FileProcessingError(
                f"Unsupported file format: {path.suffix}"
            )

        if path.stat().st_size == 0:

            raise FileProcessingError(
                "The uploaded file is empty."
            )

        return path

    def get_file_metadata(
        self,
        file_path: Path
    ) -> Dict[str, Any]:
        """
        Returns basic file metadata.
        """

        return {
            "file_name": file_path.name,
            "file_path": str(file_path.resolve()),
            "file_extension": file_path.suffix.lower(),
            "file_size_bytes": file_path.stat().st_size,
            "file_size_mb": round(
                file_path.stat().st_size / (1024 * 1024),
                3
            )
        }

    def _create_connector(
        self,
        file_path: Path,
        sheet_name: Optional[str] = None
    ):
        """
        Selects the appropriate file connector.
        """

        extension = file_path.suffix.lower()

        if extension == ".csv":

            return CSVConnector({
                "file_path": str(file_path),
                "encoding": self.encoding,
                "delimiter": self.delimiter,
                "has_header": self.has_header
            })

        if extension in {".xlsx", ".xlsm"}:

            config = {
                "file_path": str(file_path),
                "has_header": self.has_header,
                "read_only": True,
                "data_only": True
            }

            if sheet_name:

                config["sheet_name"] = sheet_name

            return ExcelConnector(config)

        raise FileProcessingError(
            f"No connector available for {extension}."
        )

    def process_file(
        self,
        file_path: str,
        sheet_name: Optional[str] = None
    ) -> Iterator[pl.DataFrame]:
        """
        Extracts records from a file in batches.

        Yields:
            Polars DataFrames.
        """

        path = self.validate_file(file_path)

        self.current_file = path

        self.file_metadata = self.get_file_metadata(path)

        connector = self._create_connector(
            path,
            sheet_name
        )

        logger.info(
            "Starting file processing: %s",
            path.name
        )

        try:

            with connector:

                if not connector.test_connection():

                    raise FileProcessingError(
                        "File connector validation failed."
                    )

                for batch_number, batch in enumerate(
                    connector.extract_batches(
                        source=str(path),
                        batch_size=self.batch_size,
                        sheet_name=sheet_name
                    ) if path.suffix.lower() in {
                        ".xlsx",
                        ".xlsm"
                    } else connector.extract_batches(
                        source=str(path),
                        batch_size=self.batch_size
                    ),
                    start=1
                ):

                    batch = batch.with_columns(
                        pl.lit(path.name).alias(
                            "_source_file"
                        ),
                        pl.lit(batch_number).alias(
                            "_batch_number"
                        )
                    )

                    logger.info(
                        "Processed file %s, batch %s, records %s",
                        path.name,
                        batch_number,
                        batch.height
                    )

                    yield batch

        except Exception as exc:

            logger.exception(
                "File processing failed: %s",
                path.name
            )

            raise FileProcessingError(
                f"Failed to process file {path.name}: {str(exc)}"
            ) from exc

        finally:

            logger.info(
                "Finished processing file: %s",
                path.name
            )

    def get_metadata(self) -> Dict[str, Any]:
        """
        Returns metadata for the most recently processed file.
        """

        return self.file_metadata.copy()