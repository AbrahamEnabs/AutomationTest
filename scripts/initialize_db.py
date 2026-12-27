import argparse
import logging
import sys

from pathlib import Path

from sqlalchemy import inspect, text
from sqlalchemy.exc import SQLAlchemyError

# Ensure backend is available in the Python import path.
BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


# ==========================================================
# IMPORT DATABASE CONFIGURATION
# ==========================================================

from app.database.connection import engine
from app.models.base import Base


# Import all models so SQLAlchemy registers their tables.
import app.models.data_source
import app.models.reconciliation
import app.models.reconciliation_run
import app.models.transaction
import app.models.matched_transaction
import app.models.exception
import app.models.matching_rule
import app.models.extraction_batch
import app.models.exception_history
import app.models.audit_log


# ==========================================================
# LOGGING CONFIGURATION
# ==========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("reconx.initialize_db")


# ==========================================================
# DATABASE CONNECTION TEST
# ==========================================================

def test_database_connection() -> bool:

    try:

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            )

        logger.info(
            "Database connection successful."
        )

        return True

    except SQLAlchemyError:

        logger.exception(
            "Database connection failed."
        )

        return False


# ==========================================================
# DATABASE TABLE INSPECTION
# ==========================================================

def get_registered_tables() -> list:

    return sorted(
        Base.metadata.tables.keys()
    )


def get_existing_tables() -> list:

    inspector = inspect(engine)

    return sorted(
        inspector.get_table_names()
    )


# ==========================================================
# DATABASE INITIALIZATION
# ==========================================================

def initialize_database(
    drop_existing: bool = False,
    confirm_drop: bool = False,
) -> None:

    logger.info(
        "Starting ReconX database initialization."
    )

    if not test_database_connection():

        raise RuntimeError(
            "Unable to connect to the configured database."
        )

    registered_tables = get_registered_tables()

    if not registered_tables:

        raise RuntimeError(
            "No SQLAlchemy models have been registered."
        )

    logger.info(
        "Registered tables: %s",
        registered_tables,
    )

    # ------------------------------------------------------
    # OPTIONAL DATABASE RESET
    # ------------------------------------------------------

    if drop_existing:

        if not confirm_drop:

            raise ValueError(
                "Database reset requires --confirm-drop."
            )

        logger.warning(
            "Dropping all registered ReconX tables."
        )

        Base.metadata.drop_all(
            bind=engine,
        )

    # ------------------------------------------------------
    # CREATE TABLES
    # ------------------------------------------------------

    logger.info(
        "Creating missing database tables."
    )

    Base.metadata.create_all(
        bind=engine,
        checkfirst=True,
    )

    # ------------------------------------------------------
    # VERIFY TABLES
    # ------------------------------------------------------

    existing_tables = get_existing_tables()

    missing_tables = [
        table
        for table in registered_tables
        if table not in existing_tables
    ]

    if missing_tables:

        raise RuntimeError(
            f"Database initialization incomplete. "
            f"Missing tables: {missing_tables}"
        )

    logger.info(
        "Database initialization completed successfully."
    )

    logger.info(
        "Verified database tables: %s",
        existing_tables,
    )


# ==========================================================
# COMMAND LINE INTERFACE
# ==========================================================

def main():

    parser = argparse.ArgumentParser(
        description="ReconX Database Initializer"
    )

    parser.add_argument(
        "--drop-existing",
        action="store_true",
        help="Drop existing registered ReconX tables before creation.",
    )

    parser.add_argument(
        "--confirm-drop",
        action="store_true",
        help="Confirm destructive database reset.",
    )

    args = parser.parse_args()

    try:

        initialize_database(
            drop_existing=args.drop_existing,
            confirm_drop=args.confirm_drop,
        )

    except Exception:

        logger.exception(
            "ReconX database initialization failed."
        )

        sys.exit(1)

    finally:

        engine.dispose()


if __name__ == "__main__":
    main()