from enum import Enum


# ======================================================
# EXCEPTION CODES
# ======================================================

class ExceptionCode(str, Enum):
    """
    Standard exception classifications used by ReconX.
    """

    # Transaction matching exceptions
    MISSING_IN_SOURCE_A = "MISSING_IN_SOURCE_A"

    MISSING_IN_SOURCE_B = "MISSING_IN_SOURCE_B"

    AMOUNT_MISMATCH = "AMOUNT_MISMATCH"

    DATE_MISMATCH = "DATE_MISMATCH"

    REFERENCE_MISMATCH = "REFERENCE_MISMATCH"

    CURRENCY_MISMATCH = "CURRENCY_MISMATCH"

    DUPLICATE_TRANSACTION = "DUPLICATE_TRANSACTION"

    POTENTIAL_MATCH = "POTENTIAL_MATCH"

    # Data quality exceptions
    INVALID_RECORD = "INVALID_RECORD"

    MISSING_REFERENCE = "MISSING_REFERENCE"

    MISSING_AMOUNT = "MISSING_AMOUNT"

    MISSING_TRANSACTION_DATE = "MISSING_TRANSACTION_DATE"

    INVALID_AMOUNT = "INVALID_AMOUNT"

    INVALID_DATE = "INVALID_DATE"

    INVALID_CURRENCY = "INVALID_CURRENCY"

    # Processing exceptions
    EXTRACTION_FAILURE = "EXTRACTION_FAILURE"

    INGESTION_FAILURE = "INGESTION_FAILURE"

    BATCH_PROCESSING_FAILURE = "BATCH_PROCESSING_FAILURE"

    # General exception
    UNCLASSIFIED = "UNCLASSIFIED"


# ======================================================
# EXCEPTION STATUS
# ======================================================

class ExceptionStatus(str, Enum):
    """
    Defines the lifecycle status of an exception.
    """

    PENDING = "PENDING"

    OPEN = "OPEN"

    INVESTIGATING = "INVESTIGATING"

    ESCALATED = "ESCALATED"

    RESOLVED = "RESOLVED"

    REJECTED = "REJECTED"

    CLOSED = "CLOSED"


# ======================================================
# EXCEPTION SEVERITY
# ======================================================

class ExceptionSeverity(str, Enum):
    """
    Defines the severity of reconciliation exceptions.
    """

    LOW = "LOW"

    MEDIUM = "MEDIUM"

    HIGH = "HIGH"

    CRITICAL = "CRITICAL"


# ======================================================
# EXCEPTION DESCRIPTIONS
# ======================================================

EXCEPTION_DESCRIPTIONS = {

    ExceptionCode.MISSING_IN_SOURCE_A:
        "Transaction exists in Source B but is missing in Source A.",

    ExceptionCode.MISSING_IN_SOURCE_B:
        "Transaction exists in Source A but is missing in Source B.",

    ExceptionCode.AMOUNT_MISMATCH:
        "Transaction amounts differ between the two sources.",

    ExceptionCode.DATE_MISMATCH:
        "Transaction dates differ beyond the configured tolerance.",

    ExceptionCode.REFERENCE_MISMATCH:
        "Transaction references do not match.",

    ExceptionCode.CURRENCY_MISMATCH:
        "Transaction currencies differ between the two sources.",

    ExceptionCode.DUPLICATE_TRANSACTION:
        "Duplicate transaction detected.",

    ExceptionCode.POTENTIAL_MATCH:
        "Multiple possible matching transactions were identified.",

    ExceptionCode.INVALID_RECORD:
        "Transaction record contains invalid or incomplete data.",

    ExceptionCode.MISSING_REFERENCE:
        "Transaction reference is missing.",

    ExceptionCode.MISSING_AMOUNT:
        "Transaction amount is missing.",

    ExceptionCode.MISSING_TRANSACTION_DATE:
        "Transaction date is missing.",

    ExceptionCode.INVALID_AMOUNT:
        "Transaction amount is invalid.",

    ExceptionCode.INVALID_DATE:
        "Transaction date is invalid.",

    ExceptionCode.INVALID_CURRENCY:
        "Transaction currency is invalid.",

    ExceptionCode.EXTRACTION_FAILURE:
        "Transaction extraction from the source failed.",

    ExceptionCode.INGESTION_FAILURE:
        "Transaction ingestion failed.",

    ExceptionCode.BATCH_PROCESSING_FAILURE:
        "Transaction batch processing failed.",

    ExceptionCode.UNCLASSIFIED:
        "The transaction exception could not be classified."
}


# ======================================================
# DEFAULT EXCEPTION SEVERITY
# ======================================================

EXCEPTION_SEVERITY_MAP = {

    ExceptionCode.MISSING_IN_SOURCE_A:
        ExceptionSeverity.HIGH,

    ExceptionCode.MISSING_IN_SOURCE_B:
        ExceptionSeverity.HIGH,

    ExceptionCode.AMOUNT_MISMATCH:
        ExceptionSeverity.HIGH,

    ExceptionCode.DATE_MISMATCH:
        ExceptionSeverity.MEDIUM,

    ExceptionCode.REFERENCE_MISMATCH:
        ExceptionSeverity.MEDIUM,

    ExceptionCode.CURRENCY_MISMATCH:
        ExceptionSeverity.CRITICAL,

    ExceptionCode.DUPLICATE_TRANSACTION:
        ExceptionSeverity.HIGH,

    ExceptionCode.POTENTIAL_MATCH:
        ExceptionSeverity.MEDIUM,

    ExceptionCode.INVALID_RECORD:
        ExceptionSeverity.HIGH,

    ExceptionCode.MISSING_REFERENCE:
        ExceptionSeverity.MEDIUM,

    ExceptionCode.MISSING_AMOUNT:
        ExceptionSeverity.HIGH,

    ExceptionCode.MISSING_TRANSACTION_DATE:
        ExceptionSeverity.MEDIUM,

    ExceptionCode.INVALID_AMOUNT:
        ExceptionSeverity.HIGH,

    ExceptionCode.INVALID_DATE:
        ExceptionSeverity.MEDIUM,

    ExceptionCode.INVALID_CURRENCY:
        ExceptionSeverity.CRITICAL,

    ExceptionCode.EXTRACTION_FAILURE:
        ExceptionSeverity.CRITICAL,

    ExceptionCode.INGESTION_FAILURE:
        ExceptionSeverity.CRITICAL,

    ExceptionCode.BATCH_PROCESSING_FAILURE:
        ExceptionSeverity.HIGH,

    ExceptionCode.UNCLASSIFIED:
        ExceptionSeverity.MEDIUM
}


# ======================================================
# HELPER FUNCTIONS
# ======================================================

def get_exception_description(code: ExceptionCode) -> str:
    """Return the description associated with an exception code."""

    return EXCEPTION_DESCRIPTIONS.get(
        code,
        "Unknown reconciliation exception."
    )


def get_exception_severity(code: ExceptionCode) -> ExceptionSeverity:
    """Return the default severity associated with an exception."""

    return EXCEPTION_SEVERITY_MAP.get(
        code,
        ExceptionSeverity.MEDIUM
    )