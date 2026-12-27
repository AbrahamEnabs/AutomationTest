import logging
import os

from celery import shared_task

from app.tasks.reconciliation_tasks import run_reconciliation_task


logger = logging.getLogger(__name__)


# ==========================================================
# SCHEDULED RECONCILIATION DISPATCHER
# ==========================================================

@shared_task(
    bind=True,
    name="app.tasks.scheduled_tasks.dispatch_scheduled_reconciliations",
    max_retries=2,
    default_retry_delay=60,
)
def dispatch_scheduled_reconciliations(self):
    """
    Dispatches configured reconciliation jobs.

    Scheduled reconciliation IDs are currently read from
    the RECONX_SCHEDULED_RECONCILIATIONS environment variable.

    Example:

    RECONX_SCHEDULED_RECONCILIATIONS=id-1,id-2,id-3

    A database-backed scheduling configuration can replace
    this environment-based dispatcher later.
    """

    configured_ids = os.getenv(
        "RECONX_SCHEDULED_RECONCILIATIONS",
        "",
    )

    reconciliation_ids = [
        item.strip()
        for item in configured_ids.split(",")
        if item.strip()
    ]

    if not reconciliation_ids:

        logger.info(
            "No scheduled reconciliations configured."
        )

        return {
            "success": True,
            "dispatched": 0,
            "message": "No scheduled reconciliations configured.",
        }

    dispatched_tasks = []

    for reconciliation_id in reconciliation_ids:

        try:

            task = run_reconciliation_task.apply_async(
                kwargs={
                    "reconciliation_id": reconciliation_id,
                    "initiated_by": "scheduler",
                }
            )

            dispatched_tasks.append({
                "reconciliation_id": reconciliation_id,
                "task_id": task.id,
                "status": "dispatched",
            })

            logger.info(
                "Scheduled reconciliation dispatched. "
                "Reconciliation ID: %s, Task ID: %s",
                reconciliation_id,
                task.id,
            )

        except Exception:

            logger.exception(
                "Failed to dispatch scheduled reconciliation. "
                "Reconciliation ID: %s",
                reconciliation_id,
            )

    return {
        "success": True,
        "dispatched": len(dispatched_tasks),
        "tasks": dispatched_tasks,
    }


# ==========================================================
# MANUAL SCHEDULED JOB TRIGGER
# ==========================================================

@shared_task(
    name="app.tasks.scheduled_tasks.trigger_scheduled_reconciliation"
)
def trigger_scheduled_reconciliation(
    reconciliation_id: str,
):

    task = run_reconciliation_task.apply_async(
        kwargs={
            "reconciliation_id": reconciliation_id,
            "initiated_by": "scheduler",
        }
    )

    return {
        "success": True,
        "reconciliation_id": reconciliation_id,
        "task_id": task.id,
        "status": "dispatched",
    }


# ==========================================================
# SCHEDULER HEALTH CHECK
# ==========================================================

@shared_task(
    name="app.tasks.scheduled_tasks.scheduler_health_check"
)
def scheduler_health_check():

    return {
        "success": True,
        "service": "ReconX Scheduler",
        "status": "operational",
    }