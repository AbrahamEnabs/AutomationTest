from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)


class ReconciliationBase(BaseModel):
    name: str = Field(
        ...,
        min_length=3,
        max_length=150
    )

    code: str = Field(
        ...,
        min_length=2,
        max_length=50
    )

    description: Optional[str] = None

    source_a_id: str

    source_b_id: str

    reconciliation_type: str = Field(
        default="TRANSACTION"
    )

    reconciliation_mode: str = Field(
        default="AUTOMATIC"
    )

    batch_size: int = Field(
        default=100_000,
        ge=1,
        le=1_000_000
    )

    reconciliation_window_hours: int = Field(
        default=24,
        ge=0
    )

    is_scheduled: bool = False

    schedule_frequency: Optional[str] = None

    schedule_expression: Optional[str] = None

    matching_config: dict[str, Any] = Field(
        default_factory=dict
    )

    exception_config: dict[str, Any] = Field(
        default_factory=dict
    )

    source_a_config: dict[str, Any] = Field(
        default_factory=dict
    )

    source_b_config: dict[str, Any] = Field(
        default_factory=dict
    )

    owner: Optional[str] = None

    department: Optional[str] = None

    @field_validator("name", "code")
    @classmethod
    def clean_text_fields(cls, value):
        return value.strip()

    @field_validator("reconciliation_type")
    @classmethod
    def validate_reconciliation_type(cls, value):
        allowed = {
            "TRANSACTION",
            "SETTLEMENT",
            "ACCOUNT",
            "CARD",
            "GENERAL_LEDGER",
            "CUSTOM"
        }

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Invalid reconciliation type. Allowed: {', '.join(sorted(allowed))}"
            )

        return value

    @field_validator("reconciliation_mode")
    @classmethod
    def validate_reconciliation_mode(cls, value):
        allowed = {
            "AUTOMATIC",
            "MANUAL",
            "HYBRID"
        }

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Invalid reconciliation mode. Allowed: {', '.join(sorted(allowed))}"
            )

        return value

    @field_validator("schedule_frequency")
    @classmethod
    def validate_schedule_frequency(cls, value):
        if value is None:
            return value

        allowed = {
            "HOURLY",
            "DAILY",
            "WEEKLY",
            "MONTHLY",
            "CUSTOM"
        }

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Invalid schedule frequency. Allowed: {', '.join(sorted(allowed))}"
            )

        return value

    @model_validator(mode="after")
    def validate_sources_and_schedule(self):
        if self.source_a_id == self.source_b_id:
            raise ValueError(
                "Source A and Source B must be different data sources."
            )

        if self.is_scheduled and not self.schedule_frequency:
            raise ValueError(
                "A schedule frequency is required for scheduled reconciliations."
            )

        if (
            self.schedule_frequency == "CUSTOM"
            and not self.schedule_expression
        ):
            raise ValueError(
                "A schedule expression is required for CUSTOM scheduling."
            )

        return self


class ReconciliationCreate(ReconciliationBase):
    pass


class ReconciliationUpdate(BaseModel):
    name: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=150
    )

    description: Optional[str] = None

    source_a_id: Optional[str] = None

    source_b_id: Optional[str] = None

    reconciliation_type: Optional[str] = None

    reconciliation_mode: Optional[str] = None

    batch_size: Optional[int] = Field(
        default=None,
        ge=1,
        le=1_000_000
    )

    reconciliation_window_hours: Optional[int] = Field(
        default=None,
        ge=0
    )

    is_scheduled: Optional[bool] = None

    schedule_frequency: Optional[str] = None

    schedule_expression: Optional[str] = None

    matching_config: Optional[dict[str, Any]] = None

    exception_config: Optional[dict[str, Any]] = None

    source_a_config: Optional[dict[str, Any]] = None

    source_b_config: Optional[dict[str, Any]] = None

    owner: Optional[str] = None

    department: Optional[str] = None

    is_active: Optional[bool] = None

    @model_validator(mode="after")
    def validate_source_pair(self):
        if (
            self.source_a_id is not None
            and self.source_b_id is not None
            and self.source_a_id == self.source_b_id
        ):
            raise ValueError(
                "Source A and Source B must be different data sources."
            )

        return self


class ReconciliationResponse(ReconciliationBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    status: str

    is_active: bool

    created_at: datetime

    updated_at: datetime


class ReconciliationRunCreate(BaseModel):
    run_type: str = Field(
        default="MANUAL"
    )

    reconciliation_date: date

    period_start: Optional[datetime] = None

    period_end: Optional[datetime] = None

    triggered_by: Optional[str] = "SYSTEM"

    execution_config: dict[str, Any] = Field(
        default_factory=dict
    )

    @field_validator("run_type")
    @classmethod
    def validate_run_type(cls, value):
        allowed = {
            "MANUAL",
            "SCHEDULED",
            "AUTOMATIC",
            "REPROCESSING",
            "RETRY"
        }

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Invalid run type. Allowed: {', '.join(sorted(allowed))}"
            )

        return value

    @model_validator(mode="after")
    def validate_period(self):
        if (
            self.period_start is not None
            and self.period_end is not None
            and self.period_start > self.period_end
        ):
            raise ValueError(
                "Period start cannot be later than period end."
            )

        return self


class ReconciliationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str

    reconciliation_id: str

    run_number: int

    run_reference: str

    run_type: str

    status: str

    reconciliation_date: date

    period_start: Optional[datetime] = None

    period_end: Optional[datetime] = None

    triggered_by: Optional[str] = None

    source_a_count: int = 0

    source_b_count: int = 0

    total_transactions: int = 0

    matched_count: int = 0

    unmatched_count: int = 0

    exception_count: int = 0

    pending_count: int = 0

    invalid_count: int = 0

    duplicate_count: int = 0

    source_a_total: Optional[Decimal] = None

    source_b_total: Optional[Decimal] = None

    matched_amount: Optional[Decimal] = None

    unmatched_amount: Optional[Decimal] = None

    execution_summary: Optional[dict[str, Any]] = None

    started_at: Optional[datetime] = None

    completed_at: Optional[datetime] = None

    created_at: datetime


class ReconciliationListResponse(BaseModel):
    total: int

    skip: int

    limit: int

    items: list[ReconciliationResponse]


class ReconciliationRunListResponse(BaseModel):
    total: int

    skip: int

    limit: int

    items: list[ReconciliationRunResponse]