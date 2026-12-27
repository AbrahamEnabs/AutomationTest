from typing import Generator

from sqlalchemy.orm import Session, sessionmaker

from app.database.connection import engine


# ======================================================
# SESSION FACTORY
# ======================================================

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False
)


# ======================================================
# DATABASE SESSION MANAGEMENT
# ======================================================

def get_session() -> Generator[Session, None, None]:
    """
    Create and provide a database session.

    The session is automatically closed after use.

    Transactions are rolled back if an exception occurs.
    """

    db = SessionLocal()

    try:
        yield db

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


# ======================================================
# MANUAL SESSION MANAGEMENT
# ======================================================

def get_db_session() -> Session:
    """
    Create and return a database session.

    Use this when a service or background task needs
    to manage its own session lifecycle.

    The caller is responsible for closing the session.
    """

    return SessionLocal()


# ======================================================
# DATABASE TRANSACTION MANAGEMENT
# ======================================================

def commit_session(db: Session) -> None:
    """
    Commit the current database transaction.
    """

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise


def rollback_session(db: Session) -> None:
    """
    Roll back the current database transaction.
    """

    db.rollback()


def close_session(db: Session) -> None:
    """
    Close an existing database session.
    """

    if db is not None:
        db.close()