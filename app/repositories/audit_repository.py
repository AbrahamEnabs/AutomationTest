from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import select, desc, and_

from app.models.audit_log import AuditLog
from app.repositories.base_repository import (
    BaseRepository,
    RepositoryValidationError,
)


class AuditRepository(BaseRepository[AuditLog]):
    """
    Repository for audit log operations.

    Audit records should generally be treated as immutable.
    """

    def __init__(self, session):
        super().__init__(
            session=session,
            model=AuditLog,
        )

    # ---------------------------------------------------------
    # CREATE AUDIT EVENT
    # ---------------------------------------------------------

    def log_event(
        self,
        action: str,
        entity_type: str,
        entity_id: str,
        description: Optional[str] = None,
        actor_id: Optional[str] = None,
        actor_name: Optional[str] = None,
        actor_type: str = "USER",
        old_values: Optional[Dict[str, Any]] = None,
        new_values: Optional[Dict[str, Any]] = None,
        event_data: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        request_id: Optional[str] = None,
        flush: bool = True,
    ) -> AuditLog:

        if not action:
            raise RepositoryValidationError(
                "Audit action is required."
            )

        if not entity_type:
            raise RepositoryValidationError(
                "Audit entity type is required."
            )

        if not entity_id:
            raise RepositoryValidationError(
                "Audit entity ID is required."
            )

        return self.create(
            {
                "action": action,
                "entity_type": entity_type,
                "entity_id": str(entity_id),
                "description": description,
                "actor_id": actor_id,
                "actor_name": actor_name,
                "actor_type": actor_type,
                "old_values": old_values,
                "new_values": new_values,
                "event_data": event_data,
                "ip_address": ip_address,
                "user_agent": user_agent,
                "request_id": request_id,
            },
            flush=flush,
        )

    # ---------------------------------------------------------
    # ENTITY HISTORY
    # ---------------------------------------------------------

    def get_entity_history(
        self,
        entity_type: str,
        entity_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditLog]:

        statement = (
            select(AuditLog)
            .where(
                and_(
                    AuditLog.entity_type == entity_type,
                    AuditLog.entity_id == str(entity_id),
                )
            )
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # ACTOR HISTORY
    # ---------------------------------------------------------

    def get_actor_history(
        self,
        actor_id: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditLog]:

        statement = (
            select(AuditLog)
            .where(AuditLog.actor_id == actor_id)
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # ACTION HISTORY
    # ---------------------------------------------------------

    def get_by_action(
        self,
        action: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditLog]:

        statement = (
            select(AuditLog)
            .where(AuditLog.action == action)
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # ENTITY TYPE HISTORY
    # ---------------------------------------------------------

    def get_by_entity_type(
        self,
        entity_type: str,
        limit: int = 100,
        offset: int = 0,
    ) -> List[AuditLog]:

        statement = (
            select(AuditLog)
            .where(AuditLog.entity_type == entity_type)
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # DATE RANGE
    # ---------------------------------------------------------

    def get_by_date_range(
        self,
        start_date: datetime,
        end_date: datetime,
        limit: int = 1000,
    ) -> List[AuditLog]:

        if start_date > end_date:
            raise RepositoryValidationError(
                "Start date cannot be later than end date."
            )

        statement = (
            select(AuditLog)
            .where(
                AuditLog.created_at >= start_date,
                AuditLog.created_at <= end_date,
            )
            .order_by(desc(AuditLog.created_at))
            .limit(limit)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # REQUEST HISTORY
    # ---------------------------------------------------------

    def get_by_request_id(
        self,
        request_id: str,
    ) -> List[AuditLog]:

        statement = (
            select(AuditLog)
            .where(AuditLog.request_id == request_id)
            .order_by(AuditLog.created_at.asc())
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # AUDIT SUMMARY
    # ---------------------------------------------------------

    def count_entity_events(
        self,
        entity_type: str,
        entity_id: str,
    ) -> int:

        return self.count(
            entity_type=entity_type,
            entity_id=str(entity_id),
        )