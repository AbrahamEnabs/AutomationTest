import logging
import logging.handlers
import sys
from pathlib import Path

from app.core.config import settings


# --------------------------------------------------
# LOGGING CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

LOG_DIRECTORY = BASE_DIR / "logs"

LOG_FILE = LOG_DIRECTORY / "reconx.log"


# --------------------------------------------------
# CREATE LOG DIRECTORY
# --------------------------------------------------

LOG_DIRECTORY.mkdir(
    parents=True,
    exist_ok=True
)


# --------------------------------------------------
# LOG FORMAT
# --------------------------------------------------

LOG_FORMAT = (
    "%(asctime)s | "
    "%(levelname)s | "
    "%(name)s | "
    "%(filename)s:%(lineno)d | "
    "%(message)s"
)

DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


# --------------------------------------------------
# LOGGING CONFIGURATION FUNCTION
# --------------------------------------------------

def configure_logging():
    """
    Configure application-wide logging.

    Supports:
    - Console logging.
    - Rotating file logging.
    - Configurable log levels.
    - Consistent log formatting.
    """

    log_level = getattr(
        logging,
        settings.LOG_LEVEL.upper(),
        logging.INFO
    )

    formatter = logging.Formatter(
        fmt=LOG_FORMAT,
        datefmt=DATE_FORMAT
    )

    root_logger = logging.getLogger()

    root_logger.setLevel(log_level)

    # Remove existing handlers to prevent duplicate logs.
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
        handler.close()

    # --------------------------------------------------
    # CONSOLE HANDLER
    # --------------------------------------------------

    console_handler = logging.StreamHandler(sys.stdout)

    console_handler.setLevel(log_level)

    console_handler.setFormatter(formatter)

    # --------------------------------------------------
    # FILE HANDLER
    # --------------------------------------------------

    file_handler = logging.handlers.RotatingFileHandler(
        filename=LOG_FILE,
        maxBytes=10 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    file_handler.setLevel(log_level)

    file_handler.setFormatter(formatter)

    # --------------------------------------------------
    # REGISTER HANDLERS
    # --------------------------------------------------

    root_logger.addHandler(console_handler)

    root_logger.addHandler(file_handler)

    # Reduce excessive logs from third-party libraries.
    logging.getLogger("sqlalchemy.engine").setLevel(
        logging.WARNING
    )

    logging.getLogger("uvicorn.access").setLevel(
        logging.INFO
    )

    logging.getLogger("celery").setLevel(
        logging.INFO
    )


# --------------------------------------------------
# LOGGER FACTORY
# --------------------------------------------------

def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger.

    Example:
        logger = get_logger(__name__)
        logger.info("Reconciliation started")
    """

    return logging.getLogger(name)


# --------------------------------------------------
# INITIALISE APPLICATION LOGGING
# --------------------------------------------------

configure_logging()

logger = get_logger("reconx")