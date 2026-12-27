from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.exception_engine.classifier import ExceptionClassifier
from app.exception_engine.exception_codes import (
    ExceptionCode,
    ExceptionSeverity,
    ExceptionStatus,
    get_exception_description,
    get_exception_severity
)
from app.exception_engine.exception_lifecycle import ExceptionLifecycle
from app.exception_engine.exception_rules import ExceptionRules


# ======================================================
# EXCEPTION MANAGER
# ======================================================

class ExceptionManager:
    """
    Central manager for reconciliation exceptions.

    Responsibilities:
    - Classify reconciliation failures.
    - Apply configurable exception rules.
    - Create exception records.
    - Manage exception status transitions.
    - Maintain lifecycle history.
    - Prepare records for database persistence.

    This class does not directly communicate with the database.
    """

    def __init__(
        self,
        classifier: Optional[ExceptionClassifier] = None,
        lifecycle: Optional[ExceptionLifecycle] = None,
        rules: Optional[ExceptionRules] = None
    ):

        self.classifier = classifier or ExceptionClassifier()

        self.lifecycle = lifecycle or ExceptionLifecycle()

        self.rules = rules or ExceptionRules()

    # --------------------------------------------------
    # CREATE EXCEPTION
    # --------------------------------------------------

    def create_exception(
        self,
        source_a: Optional[Dict[str, Any]] = None,
        source_b: Optional[Dict[str, Any]] = None,
        reconciliation_id: Optional[int] = None,
        reconciliation_run_id: Optional[int] = None,
        reconciliation_window_closed: bool = False,
        duplicate_count: int = 0,
        validation_errors: Optional[List[str]] = None,
        potential_match: bool = False,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:

        """
        Classify and prepare a new exception record.

        Returns None if no exception is identified.
        """

        classification = self.classifier.classify(
            source_a=source_a,
            source_b=source_b,
            reconciliation_window_closed=reconciliation_window_closed,
            duplicate_count=duplicate_count,
            validation_errors=validation_errors,
            potential_match=potential_match
        )

        if classification is None:
            return None

        exception_code = classification.exception_code

        context = {
            "source_a": source_a,
            "source_b": source_b,
            "reconciliation_id": reconciliation_id,
            "reconciliation_run_id": reconciliation_run_id,
            "duplicate_count": duplicate_count,
            "reconciliation_window_closed": reconciliation_window_closed
        }

        context.update(metadata or {})

        # Apply configurable exception rules.
        rule_result = self.rules.apply_rule(
            exception_code=exception_code,
            context=context
        )

        severity = classification.severity

        exception_status = classification.status

        if rule_result:

            if rule_result["severity"]:
                severity = ExceptionSeverity(
                    rule_result["severity"]
                )

            # Rules cannot prematurely open a pending missing
            # transaction while its reconciliation window is open.
            if exception_status != ExceptionStatus.PENDING:
                exception_status = ExceptionStatus(
                    rule_result["initial_status"]
                )

        timestamp = datetime.now(timezone.utc)

        exception_id = str(uuid4())

        exception_record = {

            "exception_id": exception_id,

            "reconciliation_id": reconciliation_id,

            "reconciliation_run_id": reconciliation_run_id,

            "exception_code": exception_code.value,

            "description": classification.description,

            "severity": severity.value,

            "status": exception_status.value,

            "source_a_transaction": source_a,

            "source_b_transaction": source_b,

            "details": classification.details or {},

            "metadata": metadata or {},

            "rule_id": (
                rule_result["rule_id"]
                if rule_result else None
            ),

            "created_at": timestamp,

            "updated_at": timestamp,

            "resolved_at": None,

            "history": []
        }

        # Record initial lifecycle event.
        exception_record["history"].append({

            "event_id": str(uuid4()),

            "previous_status": None,

            "new_status": exception_status.value,

            "actor": "SYSTEM",

            "reason": "Exception identified during reconciliation.",

            "timestamp": timestamp,

            "metadata": {
                "exception_code": exception_code.value
            }
        })

        return exception_record

    # --------------------------------------------------
    # UPDATE EXCEPTION STATUS
    # --------------------------------------------------

    def update_status(
        self,
        exception_record: Dict[str, Any],
        new_status: ExceptionStatus,
        actor: str,
        reason: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """Update an exception status and record its history."""

        if not exception_record:
            raise ValueError("Exception record cannot be empty.")

        current_status = ExceptionStatus(
            exception_record["status"]
        )

        lifecycle_event = self.lifecycle.transition(
            current_status=current_status,
            new_status=new_status,
            actor=actor,
            reason=reason,
            metadata=metadata
        )

        timestamp = lifecycle_event["timestamp"]

        exception_record["status"] = new_status.value

        exception_record["updated_at"] = timestamp

        if new_status == ExceptionStatus.RESOLVED:
            exception_record["resolved_at"] = timestamp

        elif new_status == ExceptionStatus.OPEN:
            exception_record["resolved_at"] = None

        exception_record.setdefault("history", []).append({

            "event_id": str(uuid4()),

            **lifecycle_event

        })

        return exception_record

    # --------------------------------------------------
    # RESOLVE EXCEPTION
    # --------------------------------------------------

    def resolve_exception(
        self,
        exception_record: Dict[str, Any],
        actor: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """Move an exception into RESOLVED status."""

        return self.update_status(
            exception_record=exception_record,
            new_status=ExceptionStatus.RESOLVED,
            actor=actor,
            reason=reason,
            metadata=metadata
        )

    # --------------------------------------------------
    # ESCALATE EXCEPTION
    # --------------------------------------------------

    def escalate_exception(
        self,
        exception_record: Dict[str, Any],
        actor: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """Escalate an exception."""

        return self.update_status(
            exception_record=exception_record,
            new_status=ExceptionStatus.ESCALATED,
            actor=actor,
            reason=reason,
            metadata=metadata
        )

    # --------------------------------------------------
    # REJECT EXCEPTION
    # --------------------------------------------------

    def reject_exception(
        self,
        exception_record: Dict[str, Any],
        actor: str,
        reason: str
    ) -> Dict[str, Any]:

        """Reject an exception after investigation."""

        return self.update_status(
            exception_record=exception_record,
            new_status=ExceptionStatus.REJECTED,
            actor=actor,
            reason=reason
        )

    # --------------------------------------------------
    # CLOSE EXCEPTION
    # --------------------------------------------------

    def close_exception(
        self,
        exception_record: Dict[str, Any],
        actor: str,
        reason: str
    ) -> Dict[str, Any]:

        """Close a resolved or rejected exception."""

        return self.update_status(
            exception_record=exception_record,
            new_status=ExceptionStatus.CLOSED,
            actor=actor,
            reason=reason
        )

    # --------------------------------------------------
    # ACTIVATE PENDING EXCEPTION
    # --------------------------------------------------

    def activate_pending_exception(
        self,
        exception_record: Dict[str, Any],
        actor: str = "SYSTEM",
        reason: str = "Reconciliation window closed."
    ) -> Dict[str, Any]:

        """
        Activate a pending exception after the reconciliation
        window closes.

        The caller must first confirm that both source extractions
        completed successfully and the reconciliation scope is final.
        """

        if exception_record.get("status") != ExceptionStatus.PENDING.value:
            raise ValueError(
                "Only pending exceptions can be activated."
            )

        return self.update_status(
            exception_record=exception_record,
            new_status=ExceptionStatus.OPEN,
            actor=actor,
            reason=reason
        )

    # --------------------------------------------------
    # GET EXCEPTION SUMMARY
    # --------------------------------------------------

    @staticmethod
    def get_exception_summary(
        exception_record: Dict[str, Any]
    ) -> Dict[str, Any]:

        """Return a simplified exception summary."""

        return {

            "exception_id": exception_record.get("exception_id"),

            "exception_code": exception_record.get("exception_code"),

            "description": exception_record.get("description"),

            "severity": exception_record.get("severity"),

            "status": exception_record.get("status"),

            "reconciliation_id": exception_record.get("reconciliation_id"),

            "reconciliation_run_id": exception_record.get(
                "reconciliation_run_id"
            ),

            "created_at": exception_record.get("created_at"),

            "updated_at": exception_record.get("updated_at"),

            "resolved_at": exception_record.get("resolved_at")
        }

    # --------------------------------------------------
    # GET EXCEPTION HISTORY
    # --------------------------------------------------

    @staticmethod
    def get_exception_history(
        exception_record: Dict[str, Any]
    ) -> List[Dict[str, Any]]:

        """Retrieve the lifecycle history of an exception."""

        return list(exception_record.get("history", []))