from typing import Any, Optional

from sqlalchemy.orm import Session

from app.repositories.reconciliation_repository import (
    ReconciliationRepository
)

from app.repositories.data_source_repository import (
    DataSourceRepository
)

from app.services.ingestion_service import (
    IngestionService
)

from app.reconciliation_engine.engine import (
    ReconciliationEngine
)


class ReconciliationServiceError(Exception):
    """Base exception for reconciliation service errors."""


class ReconciliationNotFoundError(ReconciliationServiceError):
    """Raised when reconciliation configuration is missing."""


class ReconciliationService:

    def __init__(self, db: Session):

        self.db = db

        self.repository = ReconciliationRepository(db)

        self.data_source_repository = DataSourceRepository(db)

        self.ingestion_service = IngestionService(db)

        self.engine = ReconciliationEngine()

    def create_reconciliation(
        self,
        payload: dict[str, Any]
    ):

        source_a = self.data_source_repository.get_by_id(
            payload["source_a_id"]
        )

        source_b = self.data_source_repository.get_by_id(
            payload["source_b_id"]
        )

        if not source_a or not source_b:
            raise ReconciliationServiceError(
                "Both configured data sources must exist."
            )

        if not source_a.is_active or not source_b.is_active:
            raise ReconciliationServiceError(
                "Both data sources must be active."
            )

        if source_a.id == source_b.id:
            raise ReconciliationServiceError(
                "Source A and Source B must be different."
            )

        return self.repository.create_reconciliation(
            **payload
        )

    def get_reconciliation(
        self,
        reconciliation_id: str
    ):

        reconciliation = self.repository.get_by_id(
            reconciliation_id
        )

        if not reconciliation:
            raise ReconciliationNotFoundError(
                "Reconciliation configuration not found."
            )

        return reconciliation

    def get_reconciliations(
        self,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None
    ):

        filters = {}

        if is_active is not None:
            filters["is_active"] = is_active

        return self.repository.filter_by(
            skip=skip,
            limit=limit,
            **filters
        )

    def update_reconciliation(
        self,
        reconciliation_id: str,
        payload: dict[str, Any]
    ):

        self.get_reconciliation(reconciliation_id)

        if (
            payload.get("source_a_id")
            and payload.get("source_b_id")
            and payload["source_a_id"] == payload["source_b_id"]
        ):
            raise ReconciliationServiceError(
                "Source A and Source B must be different."
            )

        return self.repository.update(
            reconciliation_id,
            **payload
        )

    def delete_reconciliation(
        self,
        reconciliation_id: str
    ):

        self.get_reconciliation(reconciliation_id)

        return self.repository.delete(
            reconciliation_id
        )

    def activate_reconciliation(
        self,
        reconciliation_id: str
    ):

        self.get_reconciliation(reconciliation_id)

        return self.repository.activate(
            reconciliation_id
        )

    def deactivate_reconciliation(
        self,
        reconciliation_id: str
    ):

        self.get_reconciliation(reconciliation_id)

        return self.repository.deactivate(
            reconciliation_id
        )

    def start_reconciliation(
        self,
        reconciliation_id: str,
        payload: Optional[dict[str, Any]] = None
    ):

        reconciliation = self.get_reconciliation(
            reconciliation_id
        )

        if not reconciliation.is_active:
            raise ReconciliationServiceError(
                "This reconciliation is inactive."
            )

        payload = payload or {}

        run = self.repository.create_run(
            reconciliation_id=reconciliation_id,
            run_type=payload.get("run_type", "MANUAL"),
            reconciliation_date=payload.get(
                "reconciliation_date"
            ),
            period_start=payload.get("period_start"),
            period_end=payload.get("period_end"),
            triggered_by=payload.get("triggered_by", "SYSTEM"),
            execution_config=payload.get(
                "execution_config", {}
            )
        )

        try:

            self.repository.start_run(run.id)

            source_a = self.data_source_repository.get_by_id(
                reconciliation.source_a_id
            )

            source_b = self.data_source_repository.get_by_id(
                reconciliation.source_b_id
            )

            if not source_a or not source_b:
                raise ReconciliationServiceError(
                    "One or both configured sources are unavailable."
                )

            source_a_result = self._ingest_source(
                reconciliation=reconciliation,
                source=source_a,
                source_name="SOURCE_A",
                payload=payload
            )

            source_b_result = self._ingest_source(
                reconciliation=reconciliation,
                source=source_b,
                source_name="SOURCE_B",
                payload=payload
            )

            source_a_data = self.ingestion_service.get_staged_data(
                reconciliation_id,
                "SOURCE_A"
            )

            source_b_data = self.ingestion_service.get_staged_data(
                reconciliation_id,
                "SOURCE_B"
            )

            self.ingestion_service.complete_ingestion(
                reconciliation_id
            )

            results = self.engine.reconcile(
                source_a=source_a_data,
                source_b=source_b_data,
                matching_config=reconciliation.matching_config,
                exception_config=reconciliation.exception_config
            )

            summary = self._build_run_summary(
                source_a_result,
                source_b_result,
                results
            )

            self.repository.complete_run(
                run.id,
                **summary
            )

            return {
                "run_id": run.id,
                "reconciliation_id": reconciliation_id,
                "status": "COMPLETED",
                "summary": summary
            }

        except Exception as exc:

            self.repository.fail_run(
                run.id,
                error_message=str(exc),
                error_details={
                    "error_type": type(exc).__name__
                }
            )

            raise ReconciliationServiceError(
                f"Reconciliation run failed: {exc}"
            ) from exc

    def _ingest_source(
        self,
        reconciliation,
        source,
        source_name: str,
        payload: dict
    ):

        source_config = (
            reconciliation.source_a_config
            if source_name == "SOURCE_A"
            else reconciliation.source_b_config
        ) or {}

        source_type = source.source_type.upper()

        batch_size = reconciliation.batch_size

        if source_type in {"CSV", "EXCEL"}:

            file_path = payload.get(
                f"{source_name.lower()}_file_path"
            )

            if not file_path:
                raise ReconciliationServiceError(
                    f"A file path is required for {source_name}."
                )

            return self.ingestion_service.ingest_file(
                reconciliation_id=reconciliation.id,
                source_name=source_name,
                file_path=file_path,
                batch_size=batch_size,
                sheet_name=source_config.get("sheet_name"),
                column_mapping=source_config.get("column_mapping")
            )

        query = payload.get(
            f"{source_name.lower()}_query"
        )

        if not query:
            query = source_config.get("query")

        if not query:
            raise ReconciliationServiceError(
                f"An extraction query is required for {source_name}."
            )

        return self.ingestion_service.ingest_database(
            reconciliation_id=reconciliation.id,
            source_id=source.id,
            query=query,
            source_name=source_name,
            batch_size=batch_size,
            column_mapping=source_config.get("column_mapping")
        )

    @staticmethod
    def _build_run_summary(
        source_a_result: dict,
        source_b_result: dict,
        results
    ):

        return {
            "source_a_count": source_a_result["total_records"],
            "source_b_count": source_b_result["total_records"],
            "total_transactions": (
                source_a_result["total_records"]
                + source_b_result["total_records"]
            ),
            "matched_count": getattr(
                results, "matched_count", 0
            ),
            "unmatched_count": getattr(
                results, "unmatched_count", 0
            ),
            "exception_count": getattr(
                results, "exception_count", 0
            ),
            "pending_count": getattr(
                results, "pending_count", 0
            ),
            "invalid_count": getattr(
                results, "invalid_count", 0
            ),
            "duplicate_count": getattr(
                results, "duplicate_count", 0
            ),
            "execution_summary": getattr(
                results, "summary", {}
            )
        }

    def get_reconciliation_runs(
        self,
        reconciliation_id: str,
        skip: int = 0,
        limit: int = 100
    ):

        self.get_reconciliation(reconciliation_id)

        return self.repository.get_run_history(
            reconciliation_id,
            skip=skip,
            limit=limit
        )

    def get_reconciliation_run(
        self,
        run_id: str
    ):

        run = self.repository.get_run(run_id)

        if not run:
            raise ReconciliationServiceError(
                "Reconciliation run not found."
            )

        return run