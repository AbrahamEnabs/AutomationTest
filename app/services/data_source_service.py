from typing import Any, Optional

from sqlalchemy.orm import Session

from app.repositories.data_source_repository import DataSourceRepository
from app.connectors.sql_server_connector import SQLServerConnector
from app.connectors.oracle_connector import OracleConnector
from app.connectors.postgresql_connector import PostgreSQLConnector
from app.connectors.mysql_connector import MySQLConnector
from app.connectors.csv_connector import CSVConnector
from app.connectors.excel_connector import ExcelConnector


class DataSourceServiceError(Exception):
    """Base exception for data source service errors."""


class DataSourceNotFoundError(DataSourceServiceError):
    """Raised when a data source cannot be found."""


class UnsupportedDataSourceError(DataSourceServiceError):
    """Raised when an unsupported source type is supplied."""


class DataSourceService:

    CONNECTORS = {
        "SQL_SERVER": SQLServerConnector,
        "ORACLE": OracleConnector,
        "POSTGRESQL": PostgreSQLConnector,
        "MYSQL": MySQLConnector,
        "CSV": CSVConnector,
        "EXCEL": ExcelConnector,
    }

    def __init__(self, db: Session):
        self.db = db
        self.repository = DataSourceRepository(db)

    def create_data_source(
        self,
        payload: dict[str, Any]
    ):
        name = payload.get("name")

        if not name:
            raise DataSourceServiceError(
                "Data source name is required."
            )

        existing = self.repository.get_by_name(name)

        if existing:
            raise DataSourceServiceError(
                f"A data source named '{name}' already exists."
            )

        source_type = payload.get("source_type", "").upper()

        if source_type not in self.CONNECTORS:
            raise UnsupportedDataSourceError(
                f"Unsupported data source type: {source_type}"
            )

        payload["source_type"] = source_type

        return self.repository.create_data_source(**payload)

    def get_data_source(
        self,
        source_id: str
    ):
        source = self.repository.get_by_id(source_id)

        if not source:
            raise DataSourceNotFoundError(
                "Data source not found."
            )

        return source

    def get_data_sources(
        self,
        skip: int = 0,
        limit: int = 100,
        source_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ):
        if skip < 0 or limit < 1:
            raise DataSourceServiceError(
                "Invalid pagination parameters."
            )

        filters = {}

        if source_type:
            filters["source_type"] = source_type.upper()

        if is_active is not None:
            filters["is_active"] = is_active

        return self.repository.get_all(
            skip=skip,
            limit=limit,
            **filters
        )

    def update_data_source(
        self,
        source_id: str,
        payload: dict[str, Any]
    ):
        source = self.get_data_source(source_id)

        if "source_type" in payload:
            source_type = payload["source_type"].upper()

            if source_type not in self.CONNECTORS:
                raise UnsupportedDataSourceError(
                    f"Unsupported source type: {source_type}"
                )

            payload["source_type"] = source_type

        return self.repository.update(
            source_id,
            **payload
        )

    def delete_data_source(
        self,
        source_id: str
    ):
        self.get_data_source(source_id)

        return self.repository.delete(source_id)

    def activate_data_source(
        self,
        source_id: str
    ):
        self.get_data_source(source_id)

        return self.repository.activate(source_id)

    def deactivate_data_source(
        self,
        source_id: str
    ):
        self.get_data_source(source_id)

        return self.repository.deactivate(source_id)

    def test_connection(
        self,
        source_id: str
    ) -> dict[str, Any]:

        source = self.get_data_source(source_id)

        source_type = source.source_type.upper()

        connector_class = self.CONNECTORS.get(source_type)

        if connector_class is None:
            raise UnsupportedDataSourceError(
                f"No connector registered for {source_type}."
            )

        config = source.connection_config or {}

        try:
            with connector_class(config) as connector:

                success = connector.test_connection()

            if success:
                self.repository.update_connection_status(
                    source_id,
                    success=True
                )

                return {
                    "success": True,
                    "source_id": source_id,
                    "message": "Connection successful."
                }

            self.repository.update_connection_status(
                source_id,
                success=False,
                error="Connection test failed."
            )

            return {
                "success": False,
                "source_id": source_id,
                "message": "Connection test failed."
            }

        except Exception as exc:

            self.repository.update_connection_status(
                source_id,
                success=False,
                error=str(exc)
            )

            return {
                "success": False,
                "source_id": source_id,
                "message": "Unable to establish connection.",
                "error": str(exc)
            }

    def get_source_statistics(self):
        return self.repository.get_source_statistics()