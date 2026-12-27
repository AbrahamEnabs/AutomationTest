from typing import Any, Optional


class ReconXException(Exception):
    """
    Base exception for all application-specific errors.
    """

    def __init__(
        self,
        message: str = "An unexpected application error occurred.",
        status_code: int = 500,
        error_code: str = "RECONX_ERROR",
        details: Optional[Any] = None
    ):
        self.message = message
        self.status_code = status_code
        self.error_code = error_code
        self.details = details

        super().__init__(self.message)


# ======================================================
# VALIDATION EXCEPTIONS
# ======================================================

class ValidationException(ReconXException):
    """Raised when application data fails validation."""

    def __init__(
        self,
        message="Validation failed.",
        details=None
    ):
        super().__init__(
            message=message,
            status_code=400,
            error_code="VALIDATION_ERROR",
            details=details
        )


class InvalidTransactionException(ValidationException):
    """Raised when a transaction contains invalid data."""

    def __init__(self, message="Invalid transaction data.", details=None):
        super().__init__(message=message, details=details)


class InvalidDataSourceException(ValidationException):
    """Raised when a data source configuration is invalid."""

    def __init__(self, message="Invalid data source configuration."):
        super().__init__(message=message)


# ======================================================
# RESOURCE EXCEPTIONS
# ======================================================

class ResourceNotFoundException(ReconXException):
    """Raised when a requested resource does not exist."""

    def __init__(
        self,
        resource="Resource",
        resource_id=None
    ):
        message = f"{resource} not found."

        if resource_id is not None:
            message = f"{resource} with ID {resource_id} not found."

        super().__init__(
            message=message,
            status_code=404,
            error_code="RESOURCE_NOT_FOUND"
        )


class DataSourceNotFoundException(ResourceNotFoundException):
    def __init__(self, data_source_id=None):
        super().__init__("Data source", data_source_id)


class TransactionNotFoundException(ResourceNotFoundException):
    def __init__(self, transaction_id=None):
        super().__init__("Transaction", transaction_id)


class ReconciliationNotFoundException(ResourceNotFoundException):
    def __init__(self, reconciliation_id=None):
        super().__init__("Reconciliation", reconciliation_id)


class ExceptionNotFoundException(ResourceNotFoundException):
    def __init__(self, exception_id=None):
        super().__init__("Exception", exception_id)


# ======================================================
# CONNECTION EXCEPTIONS
# ======================================================

class DataSourceConnectionException(ReconXException):
    """Raised when a connection to an external data source fails."""

    def __init__(
        self,
        message="Unable to connect to data source.",
        details=None
    ):
        super().__init__(
            message=message,
            status_code=503,
            error_code="DATA_SOURCE_CONNECTION_ERROR",
            details=details
        )


class DatabaseConnectionException(ReconXException):
    """Raised when the application database connection fails."""

    def __init__(self, message="Database connection failed."):
        super().__init__(
            message=message,
            status_code=503,
            error_code="DATABASE_CONNECTION_ERROR"
        )


# ======================================================
# RECONCILIATION EXCEPTIONS
# ======================================================

class ReconciliationException(ReconXException):
    """Base exception for reconciliation-related failures."""

    def __init__(
        self,
        message="Reconciliation operation failed.",
        details=None
    ):
        super().__init__(
            message=message,
            status_code=500,
            error_code="RECONCILIATION_ERROR",
            details=details
        )


class ReconciliationAlreadyRunningException(ReconXException):
    """Raised when an attempt is made to start a duplicate active run."""

    def __init__(self, message="A reconciliation run is already in progress."):
        super().__init__(
            message=message,
            status_code=409,
            error_code="RECONCILIATION_ALREADY_RUNNING"
        )


class ReconciliationStateException(ReconXException):
    """Raised when an operation is invalid for the current run state."""

    def __init__(self, message="Invalid reconciliation state transition."):
        super().__init__(
            message=message,
            status_code=409,
            error_code="INVALID_RECONCILIATION_STATE"
        )


# ======================================================
# INGESTION EXCEPTIONS
# ======================================================

class IngestionException(ReconXException):
    """Raised when transaction extraction or ingestion fails."""

    def __init__(
        self,
        message="Transaction ingestion failed.",
        details=None
    ):
        super().__init__(
            message=message,
            status_code=500,
            error_code="INGESTION_ERROR",
            details=details
        )


class FileProcessingException(ReconXException):
    """Raised when an uploaded file cannot be processed."""

    def __init__(self, message="File processing failed."):
        super().__init__(
            message=message,
            status_code=400,
            error_code="FILE_PROCESSING_ERROR"
        )


class UnsupportedFileFormatException(ReconXException):
    """Raised when an uploaded file has an unsupported format."""

    def __init__(self, file_format=None):
        message = "Unsupported file format."

        if file_format:
            message = f"File format '{file_format}' is not supported."

        super().__init__(
            message=message,
            status_code=415,
            error_code="UNSUPPORTED_FILE_FORMAT"
        )


# ======================================================
# MATCHING EXCEPTIONS
# ======================================================

class MatchingException(ReconXException):
    """Raised when transaction matching fails."""

    def __init__(
        self,
        message="Transaction matching failed.",
        details=None
    ):
        super().__init__(
            message=message,
            status_code=500,
            error_code="MATCHING_ERROR",
            details=details
        )


class MatchingRuleException(ReconXException):
    """Raised when a matching rule is invalid or cannot be applied."""

    def __init__(self, message="Invalid matching rule."):
        super().__init__(
            message=message,
            status_code=400,
            error_code="MATCHING_RULE_ERROR"
        )


# ======================================================
# EXCEPTION MANAGEMENT
# ======================================================

class ExceptionResolutionException(ReconXException):
    """Raised when an exception cannot be resolved."""

    def __init__(self, message="Unable to resolve reconciliation exception."):
        super().__init__(
            message=message,
            status_code=409,
            error_code="EXCEPTION_RESOLUTION_ERROR"
        )


# ======================================================
# PERMISSION AND SECURITY EXCEPTIONS
# ======================================================

class AuthenticationException(ReconXException):
    """Raised when authentication fails."""

    def __init__(self, message="Authentication failed."):
        super().__init__(
            message=message,
            status_code=401,
            error_code="AUTHENTICATION_ERROR"
        )


class AuthorizationException(ReconXException):
    """Raised when a user lacks permission to perform an operation."""

    def __init__(self, message="You are not authorised to perform this action."):
        super().__init__(
            message=message,
            status_code=403,
            error_code="AUTHORIZATION_ERROR"
        )


# ======================================================
# PROCESSING EXCEPTIONS
# ======================================================

class BatchProcessingException(ReconXException):
    """Raised when a transaction batch cannot be processed."""

    def __init__(
        self,
        message="Batch processing failed.",
        details=None
    ):
        super().__init__(
            message=message,
            status_code=500,
            error_code="BATCH_PROCESSING_ERROR",
            details=details
        )


class ReportGenerationException(ReconXException):
    """Raised when a report cannot be generated."""

    def __init__(self, message="Report generation failed."):
        super().__init__(
            message=message,
            status_code=500,
            error_code="REPORT_GENERATION_ERROR"
        )