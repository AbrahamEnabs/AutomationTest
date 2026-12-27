import logging

from celery import shared_task

from app.database.session import SessionLocal
from app.services.reconciliation_service import ReconciliationService


logger = logging.getLogger(__name__)


# ==========================================================
# MAIN RECONCILIATION TASK
# ==========================================================

@shared_task(
    bind=True,
    name="app.tasks.reconciliation_tasks.run_reconciliation_task",
    max_retries=2,
    default_retry_delay=120,
    acks_late=True,
    track_started=True,
)
def run_reconciliation_task(
    self,
    reconciliation_id: str,
    initiated_by: str = "system",
):
    """
    Executes a complete reconciliation run.

    The reconciliation service is responsible for:

    1. Creating the reconciliation run.
    2. Extracting both source datasets.
    3. Staging all extracted batches.
    4. Confirming both source extractions are complete.
    5. Running matching across the complete eligible datasets.
    6. Classifying unmatched transactions.
    7. Persisting reconciliation results.
    8. Updating run statistics and status.

    Matching must never be restricted to corresponding
    extraction batch numbers.
    """

    db = SessionLocal()

    try:

        logger.info(
            "Starting reconciliation task. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        reconciliation_service = ReconciliationService(db)

        result = reconciliation_service.run_reconciliation(
            reconciliation_id=reconciliation_id,
            initiated_by=initiated_by,
        )

        logger.info(
            "Reconciliation completed. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        return {
            "success": True,
            "reconciliation_id": reconciliation_id,
            "initiated_by": initiated_by,
            "result": result,
        }

    except Exception as exc:

        logger.exception(
            "Reconciliation failed. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        raise self.retry(exc=exc)

    finally:
        db.close()


# ==========================================================
# RECONCILIATION STATUS TASK
# ==========================================================

@shared_task(
    name="app.tasks.reconciliation_tasks.get_reconciliation_task_status"
)
def get_reconciliation_task_status(task_id: str):

    from app.tasks.celery_app import celery_app

    result = celery_app.AsyncResult(task_id)

    return {
        "task_id": task_id,
        "status": result.status,
        "ready": result.ready(),
        "successful": result.successful(),
        "result": result.result if result.ready() else None,
    }


# ==========================================================
# RECONCILIATION RETRY TASK
# ==========================================================

@shared_task(
    bind=True,
    name="app.tasks.reconciliation_tasks.retry_reconciliation_task",
    max_retries=2,
    default_retry_delay=120,
)
def retry_reconciliation_task(
    self,
    reconciliation_id: str,
    initiated_by: str = "system",
):

    logger.info(
        "Submitting reconciliation retry. "
        "Reconciliation ID: %s",
        reconciliation_id,
    )

    return run_reconciliation_task.apply_async(
        kwargs={
            "reconciliation_id": reconciliation_id,
            "initiated_by": initiated_by,
        }
    ).id