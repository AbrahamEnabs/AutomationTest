from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.reconciliation_repository import (
    ReconciliationRepository
)

from app.repositories.exception_repository import (
    ExceptionRepository
)

from app.repositories.transaction_repository import (
    TransactionRepository
)

from app.repositories.data_source_repository import (
    DataSourceRepository
)


class ReportingServiceError(Exception):
    """Base exception for reporting service errors."""


class ReportingService:

    def __init__(self, db: Session):

        self.db = db

        self.reconciliation_repository = ReconciliationRepository(db)

        self.exception_repository = ExceptionRepository(db)

        self.transaction_repository = TransactionRepository(db)

        self.data_source_repository = DataSourceRepository(db)

    def get_dashboard_summary(self):

        source_statistics = (
            self.data_source_repository.get_source_statistics()
        )

        exception_statistics = (
            self.exception_repository.get_exception_statistics()
        )

        return {
            "data_sources": source_statistics,
            "exceptions": exception_statistics
        }

    def get_reconciliation_report(
        self,
        reconciliation_id: str
    ):

        reconciliation = (
            self.reconciliation_repository.get_by_id(
                reconciliation_id
            )
        )

        if not reconciliation:
            raise ReportingServiceError(
                "Reconciliation not found."
            )

        runs = self.reconciliation_repository.get_run_history(
            reconciliation_id
        )

        return {
            "reconciliation_id": reconciliation_id,
            "reconciliation_name": reconciliation.name,
            "reconciliation_code": reconciliation.code,
            "total_runs": len(runs),
            "runs": [
                self._serialize_run(run)
                for run in runs
            ]
        }

    def get_run_report(
        self,
        run_id: str
    ):

        run = self.reconciliation_repository.get_run(
            run_id
        )

        if not run:
            raise ReportingServiceError(
                "Reconciliation run not found."
            )

        return {
            "run": self._serialize_run(run),
            "exceptions": (
                self.exception_repository.get_by_run(run_id)
            ),
            "transaction_statistics": (
                self.transaction_repository.get_transaction_counts(
                    run_id=run_id
                )
            )
        }

    def get_exception_report(
        self,
        reconciliation_id: Optional[str] = None,
        exception_status: Optional[str] = None,
        severity: Optional[str] = None
    ):

        filters = {}

        if reconciliation_id:
            filters["reconciliation_id"] = reconciliation_id

        if exception_status:
            filters["status"] = exception_status.upper()

        if severity:
            filters["severity"] = severity.upper()

        exceptions = self.exception_repository.filter_by(
            **filters
        )

        return {
            "total_exceptions": len(exceptions),
            "exceptions": exceptions
        }

    def get_transaction_report(
        self,
        reconciliation_id: Optional[str] = None,
        run_id: Optional[str] = None,
        matching_status: Optional[str] = None
    ):

        filters = {}

        if reconciliation_id:
            filters["reconciliation_id"] = reconciliation_id

        if run_id:
            filters["reconciliation_run_id"] = run_id

        if matching_status:
            filters["matching_status"] = matching_status.upper()

        transactions = self.transaction_repository.filter_by(
            **filters
        )

        return {
            "total_transactions": len(transactions),
            "transactions": transactions
        }

    def get_exception_statistics(
        self,
        reconciliation_id: Optional[str] = None
    ):

        return self.exception_repository.get_exception_statistics(
            reconciliation_id=reconciliation_id
        )

    def get_transaction_statistics(
        self,
        run_id: Optional[str] = None
    ):

        return self.transaction_repository.get_transaction_counts(
            run_id=run_id
        )

    @staticmethod
    def _serialize_run(run):

        return {
            "id": run.id,
            "reconciliation_id": run.reconciliation_id,
            "run_number": run.run_number,
            "run_reference": run.run_reference,
            "run_type": run.run_type,
            "status": run.status,
            "reconciliation_date": run.reconciliation_date,
            "source_a_count": run.source_a_count,
            "source_b_count": run.source_b_count,
            "total_transactions": run.total_transactions,
            "matched_count": run.matched_count,
            "unmatched_count": run.unmatched_count,
            "exception_count": run.exception_count,
            "pending_count": run.pending_count,
            "invalid_count": run.invalid_count,
            "duplicate_count": run.duplicate_count,
            "execution_summary": run.execution_summary
        }