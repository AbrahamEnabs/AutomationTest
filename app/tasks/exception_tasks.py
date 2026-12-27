import logging

from celery import shared_task

from app.database.session import SessionLocal
from app.services.exception_service import ExceptionService


logger = logging.getLogger(__name__)


# ==========================================================
# SINGLE EXCEPTION RESOLUTION TASK
# ==========================================================

@shared_task(
    bind=True,
    name="app.tasks.exception_tasks.resolve_exception_task",
    max_retries=3,
    default_retry_delay=60,
)
def resolve_exception_task(
    self,
    exception_id: str,
):

    db = SessionLocal()

    try:

        logger.info(
            "Attempting exception resolution. "
            "Exception ID: %s",
            exception_id,
        )

        exception_service = ExceptionService(db)

        result = exception_service.attempt_resolution(
            exception_id=exception_id
        )

        return {
            "success": True,
            "exception_id": exception_id,
            "result": result,
        }

    except Exception as exc:

        logger.exception(
            "Exception resolution failed. "
            "Exception ID: %s",
            exception_id,
        )

        raise self.retry(exc=exc)

    finally:
        db.close()


# ==========================================================
# BULK EXCEPTION RESOLUTION TASK
# ==========================================================

@shared_task(
    bind=True,
    name="app.tasks.exception_tasks.resolve_pending_exceptions_task",
    max_retries=2,
    default_retry_delay=120,
)
def resolve_pending_exceptions_task(
    self,
    reconciliation_id: str = None,
):

    db = SessionLocal()

    try:

        logger.info(
            "Starting pending exception resolution. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        exception_service = ExceptionService(db)

        result = exception_service.process_pending_exceptions(
            reconciliation_id=reconciliation_id
        )

        return {
            "success": True,
            "reconciliation_id": reconciliation_id,
            "result": result,
        }

    except Exception as exc:

        logger.exception(
            "Bulk exception resolution failed."
        )

        raise self.retry(exc=exc)

    finally:
        db.close()


# ==========================================================
# EXCEPTION PROCESSING HEALTH CHECK
# ==========================================================

@shared_task(
    name="app.tasks.exception_tasks.exception_health_check"
)
def exception_health_check():

    return {
        "success": True,
        "service": "ReconX Exception Engine",
        "status": "operational",
    }