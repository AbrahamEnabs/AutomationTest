from typing import Any, Optional
from uuid import uuid4

import polars as pl

from sqlalchemy.orm import Session

from app.repositories.data_source_repository import (
    DataSourceRepository
)

from app.ingestion.extractor import Extractor

from app.ingestion.file_processor import FileProcessor

from app.ingestion.batch_processor import BatchProcessor

from app.ingestion.staging_manager import StagingManager

from app.ingestion.data_standardizer import DataStandardizer

from app.ingestion.data_validator import DataValidator


class IngestionServiceError(Exception):
    """Base exception for ingestion service errors."""


class IngestionService:

    def __init__(
        self,
        db: Session,
        staging_manager: Optional[StagingManager] = None
    ):

        self.db = db

        self.data_source_repository = DataSourceRepository(db)

        self.staging_manager = (
            staging_manager or StagingManager()
        )

        self.file_processor = FileProcessor()

        self.standardizer = DataStandardizer()

        self.validator = DataValidator()

        self.batch_processor = BatchProcessor(
            standardizer=self.standardizer,
            validator=self.validator
        )

    def ingest_file(
        self,
        reconciliation_id: str,
        source_name: str,
        file_path: str,
        batch_size: int = 100_000,
        sheet_name: Optional[str] = None,
        column_mapping: Optional[dict] = None
    ):

        extraction_id = str(uuid4())

        self.staging_manager.start_session(
            reconciliation_id=reconciliation_id
        )

        total_records = 0
        total_batches = 0

        try:

            batches = self.file_processor.process_file(
                file_path=file_path,
                batch_size=batch_size,
                sheet_name=sheet_name
            )

            for batch_number, batch in enumerate(
                batches,
                start=1
            ):

                if column_mapping:
                    standardizer = DataStandardizer(
                        column_mapping=column_mapping
                    )
                else:
                    standardizer = self.standardizer

                processed = BatchProcessor(
                    standardizer=standardizer,
                    validator=self.validator
                ).process_batch(batch)

                self.staging_manager.stage_batch(
                    reconciliation_id=reconciliation_id,
                    extraction_id=extraction_id,
                    source_name=source_name,
                    batch_number=batch_number,
                    valid_data=processed.valid_data,
                    invalid_data=processed.invalid_data
                )

                total_records += processed.total_records
                total_batches += 1

            return {
                "extraction_id": extraction_id,
                "reconciliation_id": reconciliation_id,
                "source_name": source_name,
                "total_records": total_records,
                "total_batches": total_batches,
                "status": "COMPLETED"
            }

        except Exception as exc:

            self.staging_manager.fail_session(
                reconciliation_id,
                str(exc)
            )

            raise IngestionServiceError(
                f"File ingestion failed: {exc}"
            ) from exc

    def ingest_database(
        self,
        reconciliation_id: str,
        source_id: str,
        query: str,
        source_name: str,
        batch_size: int = 100_000,
        column_mapping: Optional[dict] = None
    ):

        source = self.data_source_repository.get_by_id(
            source_id
        )

        if not source:
            raise IngestionServiceError(
                "Data source not found."
            )

        if not source.is_active:
            raise IngestionServiceError(
                "Data source is inactive."
            )

        connector_class = self._get_connector(
            source.source_type
        )

        extraction_id = str(uuid4())

        connector = connector_class(
            source.connection_config or {}
        )

        extractor = Extractor(
            connector=connector,
            batch_size=batch_size
        )

        self.staging_manager.start_session(
            reconciliation_id=reconciliation_id
        )

        total_records = 0
        total_batches = 0

        try:

            if not connector.test_connection():
                raise IngestionServiceError(
                    "Unable to connect to data source."
                )

            with connector:

                for batch_number, batch in enumerate(
                    extractor.extract(
                        source=query
                    ),
                    start=1
                ):

                    standardizer = (
                        DataStandardizer(
                            column_mapping=column_mapping
                        )
                        if column_mapping
                        else self.standardizer
                    )

                    processed = BatchProcessor(
                        standardizer=standardizer,
                        validator=self.validator
                    ).process_batch(batch)

                    self.staging_manager.stage_batch(
                        reconciliation_id=reconciliation_id,
                        extraction_id=extraction_id,
                        source_name=source_name,
                        batch_number=batch_number,
                        valid_data=processed.valid_data,
                        invalid_data=processed.invalid_data
                    )

                    total_records += processed.total_records
                    total_batches += 1

            self.data_source_repository.update_extraction_success(
                source_id
            )

            return {
                "extraction_id": extraction_id,
                "reconciliation_id": reconciliation_id,
                "source_id": source_id,
                "source_name": source_name,
                "total_records": total_records,
                "total_batches": total_batches,
                "status": "COMPLETED"
            }

        except Exception as exc:

            self.staging_manager.fail_session(
                reconciliation_id,
                str(exc)
            )

            raise IngestionServiceError(
                f"Database ingestion failed: {exc}"
            ) from exc

    def get_staged_data(
        self,
        reconciliation_id: str,
        source_name: str
    ) -> pl.DataFrame:

        return self.staging_manager.get_staged_data(
            reconciliation_id=reconciliation_id,
            source_name=source_name
        )

    def get_ingestion_statistics(
        self,
        reconciliation_id: str
    ):

        return self.staging_manager.get_session_statistics(
            reconciliation_id
        )

    def complete_ingestion(
        self,
        reconciliation_id: str
    ):

        return self.staging_manager.complete_session(
            reconciliation_id
        )

    @staticmethod
    def _get_connector(source_type: str):

        from app.connectors.sql_server_connector import SQLServerConnector
        from app.connectors.oracle_connector import OracleConnector
        from app.connectors.postgresql_connector import PostgreSQLConnector
        from app.connectors.mysql_connector import MySQLConnector

        connectors = {
            "SQL_SERVER": SQLServerConnector,
            "ORACLE": OracleConnector,
            "POSTGRESQL": PostgreSQLConnector,
            "MYSQL": MySQLConnector
        }

        connector = connectors.get(source_type.upper())

        if connector is None:
            raise IngestionServiceError(
                f"Unsupported database source type: {source_type}"
            )

        return connector