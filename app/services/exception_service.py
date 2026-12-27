from typing import Any, Optional

from sqlalchemy.orm import Session

from app.repositories.exception_repository import (
    ExceptionRepository
)

from app.exception_engine.exception_manager import (
    ExceptionManager
)

from app.exception_engine.exception_resolver import (
    ExceptionResolver
)

from app.exception_engine.exception_lifecycle import (
    ExceptionLifecycle
)


class ExceptionServiceError(Exception):
    """Base exception for exception service errors."""


class ExceptionNotFoundError(ExceptionServiceError):
    """Raised when an exception does not exist."""


class ExceptionService:

    def __init__(self, db: Session):
        self.db = db

        self.repository = ExceptionRepository(db)

        self.manager = ExceptionManager()

        self.resolver = ExceptionResolver()

        self.lifecycle = ExceptionLifecycle()

    def create_exception(
        self,
        reconciliation_id: str,
        source_a: Optional[dict] = None,
        source_b: Optional[dict] = None,
        reconciliation_run_id: Optional[str] = None,
        **kwargs
    ):

        exception_data = self.manager.create_exception(
            source_a=source_a,
            source_b=source_b,
            **kwargs
        )

        exception_data["reconciliation_id"] = reconciliation_id

        exception_data["reconciliation_run_id"] = (
            reconciliation_run_id
        )

        return self.repository.create_exception(
            **self._map_exception_data(exception_data)
        )

    def get_exception(
        self,
        exception_id: str
    ):

        exception = self.repository.get_by_id(exception_id)

        if not exception:
            raise ExceptionNotFoundError(
                "Exception not found."
            )

        return exception

    def get_exceptions(
        self,
        skip: int = 0,
        limit: int = 100,
        exception_status: Optional[str] = None,
        severity: Optional[str] = None,
        exception_code: Optional[str] = None,
        reconciliation_id: Optional[str] = None
    ):

        filters = {}

        if exception_status:
            filters["status"] = exception_status.upper()

        if severity:
            filters["severity"] = severity.upper()

        if exception_code:
            filters["exception_code"] = exception_code.upper()

        if reconciliation_id:
            filters["reconciliation_id"] = reconciliation_id

        return self.repository.filter_by(
            skip=skip,
            limit=limit,
            **filters
        )

    def assign_exception(
        self,
        exception_id: str,
        assigned_to: str
    ):

        self.get_exception(exception_id)

        return self.repository.assign_exception(
            exception_id,
            assigned_to
        )

    def update_exception_status(
        self,
        exception_id: str,
        new_status: str,
        reason: Optional[str] = None,
        actor: str = "SYSTEM"
    ):

        exception = self.get_exception(exception_id)

        lifecycle_result = self.lifecycle.transition(
            current_status=exception.status,
            new_status=new_status,
            reason=reason,
            actor=actor
        )

        return self.repository.update_status(
            exception_id=exception_id,
            new_status=new_status,
            reason=reason,
            performed_by=actor
        )

    def resolve_exception(
        self,
        exception_id: str,
        reason: str,
        actor: str = "SYSTEM",
        resolution_reference: Optional[str] = None
    ):

        self.get_exception(exception_id)

        if not reason or not reason.strip():
            raise ExceptionServiceError(
                "A resolution reason is required."
            )

        return self.repository.update_status(
            exception_id=exception_id,
            new_status="RESOLVED",
            reason=reason,
            performed_by=actor
        )

    def escalate_exception(
        self,
        exception_id: str,
        reason: str,
        actor: str = "SYSTEM"
    ):

        self.get_exception(exception_id)

        if not reason or not reason.strip():
            raise ExceptionServiceError(
                "An escalation reason is required."
            )

        return self.update_exception_status(
            exception_id=exception_id,
            new_status="ESCALATED",
            reason=reason,
            actor=actor
        )

    def close_exception(
        self,
        exception_id: str,
        reason: Optional[str] = None,
        actor: str = "SYSTEM"
    ):

        self.get_exception(exception_id)

        return self.update_exception_status(
            exception_id=exception_id,
            new_status="CLOSED",
            reason=reason,
            actor=actor
        )

    def get_exception_history(
        self,
        exception_id: str
    ):

        self.get_exception(exception_id)

        return self.repository.get_exception_history(
            exception_id
        )

    def get_exception_statistics(
        self,
        reconciliation_id: Optional[str] = None
    ):

        return self.repository.get_exception_statistics(
            reconciliation_id=reconciliation_id
        )

    def attempt_resolution(
        self,
        exception_id: str,
        source_a_transactions: list,
        source_b_transactions: list,
        actor: str = "SYSTEM"
    ):

        exception = self.get_exception(exception_id)

        resolution = self.resolver.resolve(
            exception_record=exception,
            source_a_transactions=source_a_transactions,
            source_b_transactions=source_b_transactions,
            actor=actor
        )

        if resolution.get("resolved"):
            self.repository.update_status(
                exception_id=exception_id,
                new_status="RESOLVED",
                reason=resolution.get("reason"),
                performed_by=actor
            )

        return resolution

    @staticmethod
    def _map_exception_data(data: dict[str, Any]):

        return {
            "reconciliation_id": data.get("reconciliation_id"),
            "reconciliation_run_id": data.get(
                "reconciliation_run_id"
            ),
            "exception_code": data.get("exception_code"),
            "description": data.get("description"),
            "severity": data.get("severity"),
            "status": data.get("status"),
            "source_a_id": data.get("source_a_id"),
            "source_b_id": data.get("source_b_id"),
            "source_a_transaction_id": data.get(
                "source_a_transaction_id"
            ),
            "source_b_transaction_id": data.get(
                "source_b_transaction_id"
            ),
            "transaction_reference": data.get(
                "transaction_reference"
            ),
            "source_a_record": data.get("source_a"),
            "source_b_record": data.get("source_b"),
            "details": data.get("details", {}),
            "context_data": data.get("metadata", {}),
            "matching_rule_id": data.get("matching_rule_id"),
            "exception_rule_id": data.get("exception_rule_id"),
        }