from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.exception_engine.exception_codes import ExceptionStatus


# ======================================================
# EXCEPTION LIFECYCLE MANAGER
# ======================================================

class ExceptionLifecycle:
    """
    Manages exception status transitions.

    Responsibilities:
    - Validate status transitions.
    - Update exception statuses.
    - Capture transition timestamps.
    - Record transition reasons.
    - Generate lifecycle history events.

    Database persistence is handled separately by
    the exception service and repository.
    """

    # --------------------------------------------------
    # ALLOWED STATUS TRANSITIONS
    # --------------------------------------------------

    ALLOWED_TRANSITIONS = {

        ExceptionStatus.PENDING: {
            ExceptionStatus.OPEN,
            ExceptionStatus.RESOLVED,
            ExceptionStatus.CLOSED
        },

        ExceptionStatus.OPEN: {
            ExceptionStatus.INVESTIGATING,
            ExceptionStatus.RESOLVED,
            ExceptionStatus.REJECTED,
            ExceptionStatus.ESCALATED,
            ExceptionStatus.CLOSED
        },

        ExceptionStatus.INVESTIGATING: {
            ExceptionStatus.RESOLVED,
            ExceptionStatus.REJECTED,
            ExceptionStatus.ESCALATED,
            ExceptionStatus.OPEN
        },

        ExceptionStatus.ESCALATED: {
            ExceptionStatus.INVESTIGATING,
            ExceptionStatus.RESOLVED,
            ExceptionStatus.REJECTED,
            ExceptionStatus.OPEN
        },

        ExceptionStatus.RESOLVED: {
            ExceptionStatus.OPEN,
            ExceptionStatus.CLOSED
        },

        ExceptionStatus.REJECTED: {
            ExceptionStatus.OPEN,
            ExceptionStatus.CLOSED
        },

        ExceptionStatus.CLOSED: set()
    }

    # --------------------------------------------------
    # INITIALISE LIFECYCLE MANAGER
    # --------------------------------------------------

    def __init__(self):
        pass

    # --------------------------------------------------
    # VALIDATE STATUS TRANSITION
    # --------------------------------------------------

    def validate_transition(
        self,
        current_status: ExceptionStatus,
        new_status: ExceptionStatus
    ) -> bool:

        """
        Check whether a requested status transition is allowed.
        """

        current_status = self._normalise_status(current_status)

        new_status = self._normalise_status(new_status)

        if current_status == new_status:
            return True

        allowed_statuses = self.ALLOWED_TRANSITIONS.get(
            current_status,
            set()
        )

        return new_status in allowed_statuses

    # --------------------------------------------------
    # TRANSITION EXCEPTION
    # --------------------------------------------------

    def transition(
        self,
        current_status: ExceptionStatus,
        new_status: ExceptionStatus,
        actor: Optional[str] = None,
        reason: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """
        Execute a validated exception status transition.

        Returns a lifecycle event for persistence by
        the exception service.
        """

        current_status = self._normalise_status(current_status)

        new_status = self._normalise_status(new_status)

        if not self.validate_transition(
            current_status,
            new_status
        ):

            raise ValueError(
                f"Invalid exception status transition: "
                f"{current_status.value} -> {new_status.value}"
            )

        # --------------------------------------------------
        # REQUIRE REASONS FOR IMPORTANT TRANSITIONS
        # --------------------------------------------------

        if new_status in {
            ExceptionStatus.RESOLVED,
            ExceptionStatus.REJECTED,
            ExceptionStatus.ESCALATED
        }:

            if not reason or not reason.strip():
                raise ValueError(
                    f"A reason is required when moving an exception "
                    f"to {new_status.value}."
                )

        # --------------------------------------------------
        # CREATE LIFECYCLE EVENT
        # --------------------------------------------------

        timestamp = datetime.now(timezone.utc)

        lifecycle_event = {

            "previous_status": current_status.value,

            "new_status": new_status.value,

            "actor": actor,

            "reason": reason,

            "timestamp": timestamp,

            "metadata": metadata or {}
        }

        return lifecycle_event

    # --------------------------------------------------
    # ACTIVATE PENDING EXCEPTION
    # --------------------------------------------------

    def activate_pending_exception(
        self,
        actor: Optional[str] = None,
        reason: Optional[str] = None
    ) -> Dict[str, Any]:

        """
        Move a pending exception to OPEN.

        This should only be called after the relevant
        reconciliation window has closed and both source
        extractions have completed successfully.
        """

        return self.transition(
            current_status=ExceptionStatus.PENDING,
            new_status=ExceptionStatus.OPEN,
            actor=actor,
            reason=reason or "Reconciliation window closed."
        )

    # --------------------------------------------------
    # RESOLVE EXCEPTION
    # --------------------------------------------------

    def resolve_exception(
        self,
        current_status: ExceptionStatus,
        actor: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """
        Move an exception to RESOLVED.
        """

        return self.transition(
            current_status=current_status,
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
        current_status: ExceptionStatus,
        actor: str,
        reason: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:

        """
        Escalate an exception for further investigation.
        """

        return self.transition(
            current_status=current_status,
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
        current_status: ExceptionStatus,
        actor: str,
        reason: str
    ) -> Dict[str, Any]:

        """
        Reject an exception after investigation establishes
        that it should not have been raised.
        """

        return self.transition(
            current_status=current_status,
            new_status=ExceptionStatus.REJECTED,
            actor=actor,
            reason=reason
        )

    # --------------------------------------------------
    # CLOSE EXCEPTION
    # --------------------------------------------------

    def close_exception(
        self,
        current_status: ExceptionStatus,
        actor: str,
        reason: str
    ) -> Dict[str, Any]:

        """
        Close an exception that has been resolved or rejected.
        """

        return self.transition(
            current_status=current_status,
            new_status=ExceptionStatus.CLOSED,
            actor=actor,
            reason=reason
        )

    # --------------------------------------------------
    # NORMALISE STATUS
    # --------------------------------------------------

    @staticmethod
    def _normalise_status(status: Any) -> ExceptionStatus:

        """
        Accept either an ExceptionStatus enum or its string value.
        """

        if isinstance(status, ExceptionStatus):
            return status

        try:
            return ExceptionStatus(str(status).upper())

        except ValueError:
            raise ValueError(
                f"Unknown exception status: {status}"
            )