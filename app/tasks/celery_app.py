import os

from celery import Celery
from celery.schedules import crontab


# ==========================================================
# ENVIRONMENT CONFIGURATION
# ==========================================================

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379/0"
)

CELERY_BROKER_URL = os.getenv(
    "CELERY_BROKER_URL",
    REDIS_URL
)

CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    "redis://localhost:6379/1"
)

CELERY_TIMEZONE = os.getenv(
    "CELERY_TIMEZONE",
    "Africa/Lagos"
)


# ==========================================================
# CELERY APPLICATION
# ==========================================================

celery_app = Celery(
    "reconx",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.ingestion_tasks",
        "app.tasks.reconciliation_tasks",
        "app.tasks.exception_tasks",
        "app.tasks.scheduled_tasks",
    ]
)


# ==========================================================
# CELERY CONFIGURATION
# ==========================================================

celery_app.conf.update(

    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Timezone
    timezone=CELERY_TIMEZONE,
    enable_utc=True,

    # Task execution
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,

    # Worker configuration
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,

    # Result configuration
    result_expires=86400,

    # Retry configuration
    task_default_retry_delay=60,
    task_max_retries=5,

    # Task routing
    task_routes={
        "app.tasks.ingestion_tasks.*": {
            "queue": "ingestion"
        },
        "app.tasks.reconciliation_tasks.*": {
            "queue": "reconciliation"
        },
        "app.tasks.exception_tasks.*": {
            "queue": "exceptions"
        },
        "app.tasks.scheduled_tasks.*": {
            "queue": "scheduled"
        },
    },

    # Task execution limits
    task_soft_time_limit=3600,
    task_time_limit=3900,

    # Beat scheduler
    beat_schedule={
        "check-scheduled-reconciliations": {
            "task": "app.tasks.scheduled_tasks.dispatch_scheduled_reconciliations",
            "schedule": crontab(minute="*/5"),
        },
    },
)


# ==========================================================
# CELERY SIGNALS
# ==========================================================

@celery_app.task(bind=True)
def debug_task(self):
    """
    Basic task for checking whether Celery is operational.
    """

    return {
        "task_id": self.request.id,
        "status": "Celery is operational",
        "application": "ReconX",
    }