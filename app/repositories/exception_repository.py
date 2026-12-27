from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select, desc, and_

from app.models.exception import Exception as ReconciliationException
from app.models.exception_history import ExceptionHistory

from app.repositories.base_repository import (
    BaseRepository,
    RepositoryValidationError,
)


class ExceptionRepository(BaseRepository[ReconciliationException]):
    """
    Repository for reconciliation exception operations.
    """

    def __init__(self, session):
        super().__init__(
            session=session,
            model=ReconciliationException,
        )

    # ---------------------------------------------------------
    # CREATE EXCEPTION
    # ---------------------------------------------------------

    def create_exception(
        self,
        reconciliation_id: str,
        exception_code: str,
        description: str,
        severity: str = "MEDIUM",
        status: str = "OPEN",
        reconciliation_run_id: Optional[str] = None,
        source_a_id: Optional[str] = None,
        source_b_id: Optional[str] = None,
        source_a_transaction_id: Optional[str] = None,
        source_b_transaction_id: Optional[str] = None,
        transaction_reference: Optional[str] = None,
        source_a_record: Optional[Dict[str, Any]] = None,
        source_b_record: Optional[Dict[str, Any]] = None,
        details: Optional[Dict[str, Any]] = None,
        context_data: Optional[Dict[str, Any]] = None,
        matching_rule_id: Optional[str] = None,
        exception_rule_id: Optional[str] = None,
        flush: bool = True,
    ) -> ReconciliationException:

        if not reconciliation_id:
            raise RepositoryValidationError(
                "Reconciliation ID is required."
            )

        if not exception_code:
            raise RepositoryValidationError(
                "Exception code is required."
            )

        if not description:
            raise RepositoryValidationError(
                "Exception description is required."
            )

        return self.create(
            {
                "reconciliation_id": reconciliation_id,
                "reconciliation_run_id": reconciliation_run_id,
                "exception_code": exception_code,
                "description": description,
                "severity": severity.upper(),
                "status": status.upper(),
                "source_a_id": source_a_id,
                "source_b_id": source_b_id,
                "source_a_transaction_id": source_a_transaction_id,
                "source_b_transaction_id": source_b_transaction_id,
                "transaction_reference": transaction_reference,
                "source_a_record": source_a_record,
                "source_b_record": source_b_record,
                "details": details,
                "context_data": context_data,
                "matching_rule_id": matching_rule_id,
                "exception_rule_id": exception_rule_id,
                "detected_at": datetime.now(timezone.utc),
            },
            flush=flush,
        )

    # ---------------------------------------------------------
    # LOOKUP
    # ---------------------------------------------------------

    def get_by_reconciliation(
        self,
        reconciliation_id: str,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[ReconciliationException]:

        statement = (
            select(ReconciliationException)
            .where(
                ReconciliationException.reconciliation_id
                == reconciliation_id
            )
            .order_by(
                desc(ReconciliationException.detected_at)
            )
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def get_by_run(
        self,
        reconciliation_run_id: str,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[ReconciliationException]:

        statement = (
            select(ReconciliationException)
            .where(
                ReconciliationException.reconciliation_run_id
                == reconciliation_run_id
            )
            .order_by(
                desc(ReconciliationException.detected_at)
            )
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def get_by_status(
        self,
        status: str,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[ReconciliationException]:

        statement = (
            select(ReconciliationException)
            .where(
                ReconciliationException.status == status.upper()
            )
            .order_by(
                desc(ReconciliationException.detected_at)
            )
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def get_by_severity(
        self,
        severity: str,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[ReconciliationException]:

        statement = (
            select(ReconciliationException)
            .where(
                ReconciliationException.severity == severity.upper()
            )
            .order_by(
                desc(ReconciliationException.detected_at)
            )
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def get_unresolved(
        self,
        reconciliation_id: Optional[str] = None,
        limit: int = 1000,
    ) -> List[ReconciliationException]:

        statement = select(ReconciliationException).where(
            ReconciliationException.status.in_([
                "PENDING",
                "OPEN",
                "INVESTIGATING",
                "ESCALATED",
            ])
        )

        if reconciliation_id:
            statement = statement.where(
                ReconciliationException.reconciliation_id
                == reconciliation_id
            )

        statement = (
            statement
            .order_by(
                desc(ReconciliationException.detected_at)
            )
            .limit(limit)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # ASSIGNMENT
    # ---------------------------------------------------------

    def assign_exception(
        self,
        exception_id: str,
        assigned_to: str,
        flush: bool = True,
    ) -> ReconciliationException:

        if not assigned_to:
            raise RepositoryValidationError(
                "Assignee is required."
            )

        exception = self.get_by_id_or_raise(exception_id)

        previous_assignee = exception.assigned_to

        exception.assign(assigned_to)

        self._create_history(
            exception_id=exception_id,
            action="ASSIGNED",
            description="Exception assigned.",
            event_data={
                "previous_assignee": previous_assignee,
                "new_assignee": assigned_to,
            },
            performed_by="SYSTEM",
        )

        if flush:
            self.session.flush()

        return exception

    # ---------------------------------------------------------
    # STATUS UPDATE
    # ---------------------------------------------------------

    def update_status(
        self,
        exception_id: str,
        new_status: str,
        reason: Optional[str] = None,
        performed_by: str = "SYSTEM",
        flush: bool = True,
    ) -> ReconciliationException:

        exception = self.get_by_id_or_raise(exception_id)

        previous_status = exception.status

        new_status = new_status.upper()

        if new_status == "RESOLVED":

            exception.mark_resolved(
                reason=reason or "Resolved."
            )

        elif new_status == "CLOSED":

            exception.mark_closed()

        else:

            exception.status = new_status

        self._create_history(
            exception_id=exception_id,
            action="STATUS_CHANGED",
            previous_status=previous_status,
            new_status=new_status,
            description="Exception status updated.",
            reason=reason,
            performed_by=performed_by,
        )

        if flush:
            self.session.flush()

        return exception

    # ---------------------------------------------------------
    # EXCEPTION HISTORY
    # ---------------------------------------------------------

    def _create_history(
        self,
        exception_id: str,
        action: str,
        description: Optional[str] = None,
        previous_status: Optional[str] = None,
        new_status: Optional[str] = None,
        reason: Optional[str] = None,
        event_data: Optional[Dict[str, Any]] = None,
        performed_by: str = "SYSTEM",
    ) -> ExceptionHistory:

        history = ExceptionHistory(
            exception_id=exception_id,
            action=action,
            description=description,
            previous_status=previous_status,
            new_status=new_status,
            reason=reason,
            event_data=event_data,
            performed_by=performed_by,
            actor_type="SYSTEM" if performed_by == "SYSTEM" else "USER",
            created_at=datetime.now(timezone.utc),
        )

        self.session.add(history)

        return history

    def get_exception_history(
        self,
        exception_id: str,
    ) -> List[ExceptionHistory]:

        statement = (
            select(ExceptionHistory)
            .where(
                ExceptionHistory.exception_id == exception_id
            )
            .order_by(ExceptionHistory.created_at.asc())
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # STATISTICS
    # ---------------------------------------------------------

    def get_exception_statistics(
        self,
        reconciliation_id: Optional[str] = None,
    ) -> Dict[str, int]:

        filters = {}

        if reconciliation_id:
            filters["reconciliation_id"] = reconciliation_id

        total = self.count(**filters)

        open_count = self.count(
            **filters,
            status="OPEN",
        )

        pending_count = self.count(
            **filters,
            status="PENDING",
        )

        investigating_count = self.count(
            **filters,
            status="INVESTIGATING",
        )

        escalated_count = self.count(
            **filters,
            status="ESCALATED",
        )

        resolved_count = self.count(
            **filters,
            status="RESOLVED",
        )

        closed_count = self.count(
            **filters,
            status="CLOSED",
        )

        return {
            "total": total,
            "open": open_count,
            "pending": pending_count,
            "investigating": investigating_count,
            "escalated": escalated_count,
            "resolved": resolved_count,
            "closed": closed_count,
        }