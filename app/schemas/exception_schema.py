from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class ExceptionBase(BaseModel):
    exception_code: str = Field(
        ...,
        min_length=2,
        max_length=100
    )

    description: str

    severity: str = Field(
        default="MEDIUM"
    )

    status: str = Field(
        default="OPEN"
    )

    transaction_reference: Optional[str] = None

    details: dict[str, Any] = Field(
        default_factory=dict
    )

    context_data: dict[str, Any] = Field(
        default_factory=dict
    )


class ExceptionCreate(ExceptionBase):
    reconciliation_id: str

    reconciliation_run_id: Optional[str] = None

    source_a_id: Optional[str] = None

    source_b_id: Optional[str] = None

    source_a_transaction_id: Optional[str] = None

    source_b_transaction_id: Optional[str] = None

    source_a_record: Optional[dict[str, Any]] = None

    source_b_record: Optional[dict[str, Any]] = None

    matching_rule_id: Optional[str] = None

    exception_rule_id: Optional[str] = None

    assigned_to: Optional[str] = None

    @field_validator("severity")
    @classmethod
    def validate_severity(cls, value):
        allowed = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Severity must be one of: {', '.join(sorted(allowed))}"
            )

        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value):
        allowed = {
            "PENDING",
            "OPEN",
            "INVESTIGATING",
            "ESCALATED",
            "RESOLVED",
            "REJECTED",
            "CLOSED"
        }

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Invalid exception status. Allowed: {', '.join(sorted(allowed))}"
            )

        return value


class ExceptionUpdate(BaseModel):
    description: Optional[str] = None

    severity: Optional[str] = None

    details: Optional[dict[str, Any]] = None

    context_data: Optional[dict[str, Any]] = None


class ExceptionStatusUpdate(BaseModel):
    new_status: str = Field(
        ...,
        description="The requested new exception status."
    )

    reason: Optional[str] = None

    performed_by: Optional[str] = "SYSTEM"


class ExceptionAssignment(BaseModel):
    assigned_to: str = Field(
        ...,
        min_length=2,
        max_length=150
    )

    assigned_by: Optional[str] = "SYSTEM"

    reason: Optional[str] = None


class ExceptionResolution(BaseModel):
    resolution_reason: str = Field(
        ...,
        min_length=3,
        max_length=2000
    )

    resolution_reference: Optional[str] = None

    resolved_by: Optional[str] = "SYSTEM"

    resolution_data: dict[str, Any] = Field(
        default_factory=dict
    )


class ExceptionEscalation(BaseModel):
    reason: str = Field(
        ...,
        min_length=3,
        max_length=2000
    )

    escalated_by: Optional[str] = "SYSTEM"

    assigned_to: Optional[str] = None


class ExceptionHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str

    exception_id: str

    action: str

    previous_status: Optional[str] = None

    new_status: Optional[str] = None

    description: Optional[str] = None

    reason: Optional[str] = None

    event_data: Optional[dict[str, Any]] = None

    performed_by: Optional[str] = None

    actor_type: Optional[str] = None

    created_at: datetime


class ExceptionResponse(ExceptionBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    reconciliation_id: str

    reconciliation_run_id: Optional[str] = None

    source_a_id: Optional[str] = None

    source_b_id: Optional[str] = None

    source_a_transaction_id: Optional[str] = None

    source_b_transaction_id: Optional[str] = None

    source_a_record: Optional[dict[str, Any]] = None

    source_b_record: Optional[dict[str, Any]] = None

    matching_rule_id: Optional[str] = None

    exception_rule_id: Optional[str] = None

    assigned_to: Optional[str] = None

    resolution_reason: Optional[str] = None

    resolution_reference: Optional[str] = None

    detected_at: datetime

    resolved_at: Optional[datetime] = None

    closed_at: Optional[datetime] = None

    escalated_at: Optional[datetime] = None

    created_at: datetime

    updated_at: datetime


class ExceptionListResponse(BaseModel):
    total: int

    skip: int

    limit: int

    items: list[ExceptionResponse]


class ExceptionStatisticsResponse(BaseModel):
    total_exceptions: int

    pending: int = 0

    open: int = 0

    investigating: int = 0

    escalated: int = 0

    resolved: int = 0

    rejected: int = 0

    closed: int = 0

    critical: int = 0

    high: int = 0

    medium: int = 0

    low: int = 0