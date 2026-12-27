from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.engine import Engine

from app.core.config import settings


# ======================================================
# DATABASE ENGINE CONFIGURATION
# ======================================================

DATABASE_URL = settings.DATABASE_URL


def create_database_engine() -> Engine:
    """
    Create and configure the SQLAlchemy database engine.

    The engine manages database connections and connection pooling.

    PostgreSQL is the primary application database.
    SQLite support is included for lightweight testing.
    """

    engine_options = {
        "pool_pre_ping": True,
        "echo": settings.DATABASE_ECHO,
    }

    # --------------------------------------------------
    # CONNECTION POOL CONFIGURATION
    # --------------------------------------------------

    if not DATABASE_URL.startswith("sqlite"):
        engine_options.update({
            "pool_size": settings.DATABASE_POOL_SIZE,
            "max_overflow": settings.DATABASE_MAX_OVERFLOW,
            "pool_timeout": settings.DATABASE_POOL_TIMEOUT,
            "pool_recycle": settings.DATABASE_POOL_RECYCLE,
        })

    else:
        # SQLite requires special connection handling.
        from sqlalchemy.pool import StaticPool

        if DATABASE_URL.endswith(":memory:"):
            engine_options.update({
                "connect_args": {
                    "check_same_thread": False
                },
                "poolclass": StaticPool,
            })
        else:
            engine_options.update({
                "connect_args": {
                    "check_same_thread": False
                }
            })

    return create_engine(
        DATABASE_URL,
        **engine_options
    )


# ======================================================
# INITIALISE DATABASE ENGINE
# ======================================================

engine = create_database_engine()


# ======================================================
# DATABASE CONNECTION TEST
# ======================================================

def test_database_connection() -> bool:
    """
    Test whether ReconX can successfully connect
    to its application database.

    Returns:
        bool: True if connection succeeds, otherwise False.
    """

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return True

    except SQLAlchemyError:
        return False


# ======================================================
# DATABASE SHUTDOWN
# ======================================================

def close_database_connection() -> None:
    """
    Dispose of the database connection pool.

    This should be called when the application shuts down.
    """

    engine.dispose()