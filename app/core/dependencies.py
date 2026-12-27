from typing import Generator

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings


def get_db() -> Generator[Session, None, None]:
    """
    Provide a database session to FastAPI endpoints.

    A new session is created for each request and
    automatically closed when the request finishes.
    """

    # Import here to avoid circular imports.
    from app.database.session import SessionLocal

    db = SessionLocal()

    try:
        yield db

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def get_app_settings() -> Settings:
    """
    Provide application configuration to routes
    and other application components.
    """

    return get_settings()