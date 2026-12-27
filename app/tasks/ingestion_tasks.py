import logging

from celery import shared_task

from app.database.session import SessionLocal
from app.services.ingestion_service import IngestionService


logger = logging.getLogger(__name__)


# ==========================================================
# DATABASE INGESTION TASK
# ==========================================================

@shared_task(
    bind=True,
    name="app.tasks.ingestion_tasks.ingest_database_task",
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
)
def ingest_database_task(
    self,
    reconciliation_id: str,
    data_source_id: str,
    query: str = None,
    batch_size: int = 100000,
):
    """
    Extracts records from a configured database source
    and stages them for reconciliation.

    Extraction batches are used for memory management.
    They must not restrict matching across batches.
    """

    db = SessionLocal()

    try:
        logger.info(
            "Starting database ingestion. "
            "Reconciliation ID: %s, Data Source ID: %s",
            reconciliation_id,
            data_source_id,
        )

        ingestion_service = IngestionService(db)

        result = ingestion_service.ingest_database(
            reconciliation_id=reconciliation_id,
            data_source_id=data_source_id,
            query=query,
            batch_size=batch_size,
        )

        logger.info(
            "Database ingestion completed. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        return {
            "success": True,
            "reconciliation_id": reconciliation_id,
            "data_source_id": data_source_id,
            "result": result,
        }

    except Exception as exc:

        logger.exception(
            "Database ingestion failed. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        try:
            raise self.retry(exc=exc)

        except self.MaxRetriesExceededError:
            raise

    finally:
        db.close()


# ==========================================================
# FILE INGESTION TASK
# ==========================================================

@shared_task(
    bind=True,
    name="app.tasks.ingestion_tasks.ingest_file_task",
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
)
def ingest_file_task(
    self,
    reconciliation_id: str,
    file_path: str,
    file_type: str,
    batch_size: int = 100000,
):
    """
    Processes uploaded CSV or Excel files.

    The file processor validates, standardizes and
    stages records for reconciliation.
    """

    db = SessionLocal()

    try:
        logger.info(
            "Starting file ingestion. "
            "Reconciliation ID: %s, File: %s",
            reconciliation_id,
            file_path,
        )

        ingestion_service = IngestionService(db)

        result = ingestion_service.ingest_file(
            reconciliation_id=reconciliation_id,
            file_path=file_path,
            file_type=file_type,
            batch_size=batch_size,
        )

        logger.info(
            "File ingestion completed. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        return {
            "success": True,
            "reconciliation_id": reconciliation_id,
            "file_path": file_path,
            "file_type": file_type,
            "result": result,
        }

    except Exception as exc:

        logger.exception(
            "File ingestion failed. "
            "Reconciliation ID: %s",
            reconciliation_id,
        )

        raise self.retry(exc=exc)

    finally:
        db.close()


# ==========================================================
# INGESTION HEALTH CHECK
# ==========================================================

@shared_task(
    name="app.tasks.ingestion_tasks.ingestion_health_check"
)
def ingestion_health_check():

    return {
        "success": True,
        "service": "ReconX Ingestion Service",
        "status": "operational",
    }