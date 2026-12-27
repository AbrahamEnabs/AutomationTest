from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select, desc

from app.models.data_source import DataSource

from app.repositories.base_repository import (
    BaseRepository,
    RepositoryValidationError,
)


class DataSourceRepository(BaseRepository[DataSource]):
    """
    Repository for registered data sources.
    """

    def __init__(self, session):
        super().__init__(
            session=session,
            model=DataSource,
        )

    # ---------------------------------------------------------
    # CREATE DATA SOURCE
    # ---------------------------------------------------------

    def create_data_source(
        self,
        name: str,
        source_type: str,
        connection_config: Dict[str, Any],
        description: Optional[str] = None,
        source_identifier: Optional[str] = None,
        owner: Optional[str] = None,
        environment: Optional[str] = None,
        default_batch_size: int = 100000,
        extraction_config: Optional[Dict[str, Any]] = None,
        flush: bool = True,
    ) -> DataSource:

        if not name:
            raise RepositoryValidationError(
                "Data source name is required."
            )

        if not source_type:
            raise RepositoryValidationError(
                "Data source type is required."
            )

        if not isinstance(connection_config, dict):
            raise RepositoryValidationError(
                "Connection configuration must be a dictionary."
            )

        if default_batch_size <= 0:
            raise RepositoryValidationError(
                "Default batch size must be positive."
            )

        if self.exists(name=name):
            raise RepositoryValidationError(
                f"A data source named '{name}' already exists."
            )

        return self.create(
            {
                "name": name,
                "source_type": source_type.upper(),
                "connection_config": connection_config,
                "description": description,
                "source_identifier": source_identifier,
                "owner": owner,
                "environment": environment,
                "default_batch_size": default_batch_size,
                "extraction_config": extraction_config,
                "is_active": True,
                "status": "ACTIVE",
                "connection_status": "UNKNOWN",
            },
            flush=flush,
        )

    # ---------------------------------------------------------
    # LOOKUP
    # ---------------------------------------------------------

    def get_by_name(
        self,
        name: str,
    ) -> Optional[DataSource]:

        return self.get_first(name=name)

    def get_by_source_type(
        self,
        source_type: str,
        active_only: bool = False,
    ) -> List[DataSource]:

        statement = select(DataSource).where(
            DataSource.source_type == source_type.upper()
        )

        if active_only:
            statement = statement.where(
                DataSource.is_active.is_(True)
            )

        statement = statement.order_by(
            DataSource.name.asc()
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def get_active_sources(self) -> List[DataSource]:

        statement = (
            select(DataSource)
            .where(DataSource.is_active.is_(True))
            .order_by(DataSource.name.asc())
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # CONNECTION STATUS
    # ---------------------------------------------------------

    def update_connection_status(
        self,
        source_id: str,
        status: str,
        error_message: Optional[str] = None,
        flush: bool = True,
    ) -> DataSource:

        source = self.get_by_id_or_raise(source_id)

        normalised_status = status.upper()

        if normalised_status == "CONNECTED":

            source.mark_connection_success()

        elif normalised_status == "FAILED":

            source.mark_connection_failure(
                error_message or "Connection failed."
            )

        elif normalised_status in (
            "UNKNOWN",
            "DISCONNECTED",
            "TESTING",
        ):

            source.connection_status = normalised_status

            if error_message:
                source.last_error = error_message

        else:

            raise RepositoryValidationError(
                f"Unsupported connection status: {status}"
            )

        if flush:
            self.session.flush()

        return source

    # ---------------------------------------------------------
    # EXTRACTION STATUS
    # ---------------------------------------------------------

    def update_extraction_success(
        self,
        source_id: str,
        flush: bool = True,
    ) -> DataSource:

        source = self.get_by_id_or_raise(source_id)

        source.mark_extraction_success()

        if flush:
            self.session.flush()

        return source

    # ---------------------------------------------------------
    # ACTIVATE / DEACTIVATE
    # ---------------------------------------------------------

    def activate(
        self,
        source_id: str,
        flush: bool = True,
    ) -> DataSource:

        source = self.get_by_id_or_raise(source_id)

        source.is_active = True
        source.status = "ACTIVE"

        if flush:
            self.session.flush()

        return source

    def deactivate(
        self,
        source_id: str,
        flush: bool = True,
    ) -> DataSource:

        source = self.get_by_id_or_raise(source_id)

        source.is_active = False
        source.status = "INACTIVE"

        if flush:
            self.session.flush()

        return source

    # ---------------------------------------------------------
    # UPDATE CONFIGURATION
    # ---------------------------------------------------------

    def update_connection_config(
        self,
        source_id: str,
        connection_config: Dict[str, Any],
        flush: bool = True,
    ) -> DataSource:

        if not isinstance(connection_config, dict):
            raise RepositoryValidationError(
                "Connection configuration must be a dictionary."
            )

        source = self.get_by_id_or_raise(source_id)

        source.connection_config = connection_config

        source.connection_status = "UNKNOWN"

        if flush:
            self.session.flush()

        return source

    def update_extraction_config(
        self,
        source_id: str,
        extraction_config: Dict[str, Any],
        flush: bool = True,
    ) -> DataSource:

        if not isinstance(extraction_config, dict):
            raise RepositoryValidationError(
                "Extraction configuration must be a dictionary."
            )

        source = self.get_by_id_or_raise(source_id)

        source.extraction_config = extraction_config

        if flush:
            self.session.flush()

        return source

    # ---------------------------------------------------------
    # SEARCH
    # ---------------------------------------------------------

    def search(
        self,
        keyword: str,
        limit: int = 100,
    ) -> List[DataSource]:

        statement = (
            select(DataSource)
            .where(
                DataSource.name.ilike(f"%{keyword}%")
            )
            .order_by(DataSource.name.asc())
            .limit(limit)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # SOURCE STATISTICS
    # ---------------------------------------------------------

    def get_source_statistics(self) -> Dict[str, int]:

        return {
            "total_sources": self.count(),
            "active_sources": self.count(is_active=True),
            "inactive_sources": self.count(is_active=False),
        }