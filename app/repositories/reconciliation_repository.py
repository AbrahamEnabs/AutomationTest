from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional
from uuid import uuid4

from sqlalchemy import select, desc, func

from app.models.reconciliation import Reconciliation
from app.models.reconciliation_run import ReconciliationRun

from app.repositories.base_repository import (
    BaseRepository,
    RepositoryValidationError,
)


class ReconciliationRepository(BaseRepository[Reconciliation]):
    """
    Repository for reconciliation configurations and execution runs.
    """

    def __init__(self, session):
        super().__init__(
            session=session,
            model=Reconciliation,
        )

    # ---------------------------------------------------------
    # CREATE RECONCILIATION
    # ---------------------------------------------------------

    def create_reconciliation(
        self,
        name: str,
        code: str,
        source_a_id: str,
        source_b_id: str,
        description: Optional[str] = None,
        reconciliation_type: str = "TWO_WAY",
        reconciliation_mode: str = "STANDARD",
        batch_size: int = 100000,
        reconciliation_window_hours: int = 24,
        is_scheduled: bool = False,
        schedule_frequency: Optional[str] = None,
        schedule_expression: Optional[str] = None,
        matching_config: Optional[Dict[str, Any]] = None,
        exception_config: Optional[Dict[str, Any]] = None,
        source_a_config: Optional[Dict[str, Any]] = None,
        source_b_config: Optional[Dict[str, Any]] = None,
        owner: Optional[str] = None,
        department: Optional[str] = None,
        flush: bool = True,
    ) -> Reconciliation:

        if not name or not code:
            raise RepositoryValidationError(
                "Reconciliation name and code are required."
            )

        if not source_a_id or not source_b_id:
            raise RepositoryValidationError(
                "Both data source IDs are required."
            )

        if source_a_id == source_b_id:
            raise RepositoryValidationError(
                "Source A and Source B must be different."
            )

        if batch_size <= 0:
            raise RepositoryValidationError(
                "Batch size must be positive."
            )

        if reconciliation_window_hours < 0:
            raise RepositoryValidationError(
                "Reconciliation window cannot be negative."
            )

        if self.exists(code=code):
            raise RepositoryValidationError(
                f"Reconciliation code '{code}' already exists."
            )

        return self.create(
            {
                "name": name,
                "code": code,
                "description": description,
                "source_a_id": source_a_id,
                "source_b_id": source_b_id,
                "reconciliation_type": reconciliation_type,
                "reconciliation_mode": reconciliation_mode,
                "batch_size": batch_size,
                "reconciliation_window_hours": reconciliation_window_hours,
                "is_scheduled": is_scheduled,
                "schedule_frequency": schedule_frequency,
                "schedule_expression": schedule_expression,
                "matching_config": matching_config,
                "exception_config": exception_config,
                "source_a_config": source_a_config,
                "source_b_config": source_b_config,
                "owner": owner,
                "department": department,
                "status": "ACTIVE",
                "is_active": True,
            },
            flush=flush,
        )

    # ---------------------------------------------------------
    # LOOKUP
    # ---------------------------------------------------------

    def get_by_code(
        self,
        code: str,
    ) -> Optional[Reconciliation]:

        return self.get_first(code=code)

    def get_active_reconciliations(
        self,
        limit: int = 1000,
    ) -> List[Reconciliation]:

        statement = (
            select(Reconciliation)
            .where(
                Reconciliation.is_active.is_(True)
            )
            .order_by(Reconciliation.name.asc())
            .limit(limit)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def get_by_data_source(
        self,
        data_source_id: str,
    ) -> List[Reconciliation]:

        statement = (
            select(Reconciliation)
            .where(
                (
                    Reconciliation.source_a_id == data_source_id
                )
                |
                (
                    Reconciliation.source_b_id == data_source_id
                )
            )
            .order_by(Reconciliation.name.asc())
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # CONFIGURATION MANAGEMENT
    # ---------------------------------------------------------

    def activate(
        self,
        reconciliation_id: str,
        flush: bool = True,
    ) -> Reconciliation:

        reconciliation = self.get_by_id_or_raise(
            reconciliation_id
        )

        reconciliation.activate()

        if flush:
            self.session.flush()

        return reconciliation

    def deactivate(
        self,
        reconciliation_id: str,
        flush: bool = True,
    ) -> Reconciliation:

        reconciliation = self.get_by_id_or_raise(
            reconciliation_id
        )

        reconciliation.deactivate()

        if flush:
            self.session.flush()

        return reconciliation

    def update_configuration(
        self,
        reconciliation_id: str,
        configuration: Dict[str, Any],
        flush: bool = True,
    ) -> Reconciliation:

        allowed_fields = {
            "name",
            "description",
            "reconciliation_type",
            "reconciliation_mode",
            "batch_size",
            "reconciliation_window_hours",
            "is_scheduled",
            "schedule_frequency",
            "schedule_expression",
            "matching_config",
            "exception_config",
            "source_a_config",
            "source_b_config",
            "owner",
            "department",
        }

        invalid_fields = set(configuration) - allowed_fields

        if invalid_fields:
            raise RepositoryValidationError(
                f"Unsupported configuration fields: {invalid_fields}"
            )

        reconciliation = self.get_by_id_or_raise(
            reconciliation_id
        )

        for field, value in configuration.items():
            setattr(reconciliation, field, value)

        if flush:
            self.session.flush()

        return reconciliation

    # ---------------------------------------------------------
    # CREATE RECONCILIATION RUN
    # ---------------------------------------------------------

    def create_run(
        self,
        reconciliation_id: str,
        run_type: str = "MANUAL",
        reconciliation_date: Optional[datetime] = None,
        period_start: Optional[datetime] = None,
        period_end: Optional[datetime] = None,
        triggered_by: Optional[str] = None,
        execution_config: Optional[Dict[str, Any]] = None,
        flush: bool = True,
    ) -> ReconciliationRun:

        reconciliation = self.get_by_id_or_raise(
            reconciliation_id
        )

        if not reconciliation.is_active:
            raise RepositoryValidationError(
                "Cannot execute an inactive reconciliation."
            )

        last_run_number = self.session.execute(
            select(
                func.max(ReconciliationRun.run_number)
            ).where(
                ReconciliationRun.reconciliation_id
                == reconciliation_id
            )
        ).scalar_one()

        next_run_number = (last_run_number or 0) + 1

        run_reference = (
            f"RCN-{reconciliation.code}-"
            f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-"
            f"{uuid4().hex[:8].upper()}"
        )

        run = ReconciliationRun(
            reconciliation_id=reconciliation_id,
            run_number=next_run_number,
            run_reference=run_reference,
            run_type=run_type.upper(),
            status="PENDING",
            reconciliation_date=reconciliation_date,
            period_start=period_start,
            period_end=period_end,
            triggered_by=triggered_by,
            execution_config=execution_config,
            source_a_count=0,
            source_b_count=0,
            total_transactions=0,
            matched_count=0,
            unmatched_count=0,
            exception_count=0,
            pending_count=0,
            invalid_count=0,
            duplicate_count=0,
        )

        self.session.add(run)

        if flush:
            self.session.flush()

        return run

    # ---------------------------------------------------------
    # RUN LOOKUP
    # ---------------------------------------------------------

    def get_run(
        self,
        run_id: str,
    ) -> Optional[ReconciliationRun]:

        statement = select(ReconciliationRun).where(
            ReconciliationRun.id == run_id
        )

        return self.session.execute(
            statement
        ).scalar_one_or_none()

    def get_run_by_reference(
        self,
        run_reference: str,
    ) -> Optional[ReconciliationRun]:

        statement = select(ReconciliationRun).where(
            ReconciliationRun.run_reference == run_reference
        )

        return self.session.execute(
            statement
        ).scalar_one_or_none()

    def get_run_history(
        self,
        reconciliation_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[ReconciliationRun]:

        statement = (
            select(ReconciliationRun)
            .where(
                ReconciliationRun.reconciliation_id
                == reconciliation_id
            )
            .order_by(
                desc(ReconciliationRun.created_at)
            )
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # RUN STATUS
    # ---------------------------------------------------------

    def start_run(
        self,
        run_id: str,
        flush: bool = True,
    ) -> ReconciliationRun:

        run = self.get_run(run_id)

        if run is None:
            raise RepositoryValidationError(
                f"Reconciliation run '{run_id}' was not found."
            )

        run.mark_started()

        if flush:
            self.session.flush()

        return run

    def complete_run(
        self,
        run_id: str,
        statistics: Dict[str, Any],
        flush: bool = True,
    ) -> ReconciliationRun:

        run = self.get_run(run_id)

        if run is None:
            raise RepositoryValidationError(
                f"Reconciliation run '{run_id}' was not found."
            )

        allowed_fields = {
            "source_a_count",
            "source_b_count",
            "total_transactions",
            "matched_count",
            "unmatched_count",
            "exception_count",
            "pending_count",
            "invalid_count",
            "duplicate_count",
            "source_a_total",
            "source_b_total",
            "matched_amount",
            "unmatched_amount",
            "execution_summary",
        }

        for field, value in statistics.items():

            if field not in allowed_fields:
                raise RepositoryValidationError(
                    f"Unsupported run statistic: {field}"
                )

            setattr(run, field, value)

        run.mark_completed()

        if flush:
            self.session.flush()

        return run

    def fail_run(
        self,
        run_id: str,
        error_message: str,
        error_details: Optional[Dict[str, Any]] = None,
        flush: bool = True,
    ) -> ReconciliationRun:

        run = self.get_run(run_id)

        if run is None:
            raise RepositoryValidationError(
                f"Reconciliation run '{run_id}' was not found."
            )

        run.mark_failed(
            error_message,
            error_details,
        )

        if flush:
            self.session.flush()

        return run

    # ---------------------------------------------------------
    # RUN STATISTICS
    # ---------------------------------------------------------

    def get_run_statistics(
        self,
        reconciliation_id: str,
    ) -> Dict[str, int]:

        runs = self.get_run_history(
            reconciliation_id,
            limit=100000,
        )

        return {
            "total_runs": len(runs),
            "completed_runs": sum(
                run.status == "COMPLETED"
                for run in runs
            ),
            "failed_runs": sum(
                run.status == "FAILED"
                for run in runs
            ),
            "running_runs": sum(
                run.status == "RUNNING"
                for run in runs
            ),
            "pending_runs": sum(
                run.status == "PENDING"
                for run in runs
            ),
        }