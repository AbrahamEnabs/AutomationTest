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


class TransactionBase(BaseModel):
    external_transaction_id: Optional[str] = None

    transaction_reference: str = Field(
        ...,
        min_length=1,
        max_length=255
    )

    transaction_type: Optional[str] = None

    amount: Decimal = Field(
        ...,
        max_digits=20,
        decimal_places=4
    )

    currency: str = Field(
        ...,
        min_length=3,
        max_length=3
    )

    transaction_fee: Optional[Decimal] = Field(
        default=None,
        max_digits=20,
        decimal_places=4
    )

    net_amount: Optional[Decimal] = Field(
        default=None,
        max_digits=20,
        decimal_places=4
    )

    transaction_date: date

    transaction_timestamp: Optional[datetime] = None

    settlement_date: Optional[date] = None

    value_date: Optional[date] = None

    account_number: Optional[str] = None

    source_account: Optional[str] = None

    destination_account: Optional[str] = None

    counterparty_name: Optional[str] = None

    counterparty_reference: Optional[str] = None

    description: Optional[str] = None

    narration: Optional[str] = None

    @field_validator("transaction_reference")
    @classmethod
    def validate_reference(cls, value):
        value = value.strip()

        if not value:
            raise ValueError(
                "Transaction reference cannot be empty."
            )

        return value

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value):
        value = value.strip().upper()

        if len(value) != 3 or not value.isalpha():
            raise ValueError(
                "Currency must be a valid three-letter currency code."
            )

        return value

    @field_validator(
        "amount",
        "transaction_fee",
        "net_amount"
    )
    @classmethod
    def validate_decimal_values(cls, value):
        if value is not None and not value.is_finite():
            raise ValueError(
                "Transaction monetary values must be finite."
            )

        return value

    @model_validator(mode="after")
    def validate_transaction_values(self):
        if (
            self.transaction_fee is not None
            and self.transaction_fee < 0
        ):
            raise ValueError(
                "Transaction fee cannot be negative."
            )

        if (
            self.settlement_date is not None
            and self.transaction_date > self.settlement_date
        ):
            raise ValueError(
                "Settlement date cannot be earlier than transaction date."
            )

        return self


class TransactionCreate(TransactionBase):
    reconciliation_id: str

    reconciliation_run_id: Optional[str] = None

    data_source_id: str

    extraction_batch_id: Optional[str] = None

    source_record_number: Optional[int] = Field(
        default=None,
        ge=1
    )

    source_file_name: Optional[str] = None

    source_batch_number: Optional[int] = Field(
        default=None,
        ge=1
    )

    raw_data: dict[str, Any] = Field(
        default_factory=dict
    )

    additional_data: dict[str, Any] = Field(
        default_factory=dict
    )


class TransactionUpdate(BaseModel):
    transaction_reference: Optional[str] = None

    amount: Optional[Decimal] = Field(
        default=None,
        max_digits=20,
        decimal_places=4
    )

    currency: Optional[str] = Field(
        default=None,
        min_length=3,
        max_length=3
    )

    transaction_date: Optional[date] = None

    settlement_date: Optional[date] = None

    description: Optional[str] = None

    narration: Optional[str] = None

    additional_data: Optional[dict[str, Any]] = None


class TransactionResponse(TransactionBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    reconciliation_id: str

    reconciliation_run_id: Optional[str] = None

    data_source_id: str

    extraction_batch_id: Optional[str] = None

    record_status: str

    validation_status: str

    validation_errors: Optional[list[Any]] = None

    is_duplicate: bool

    duplicate_group_id: Optional[str] = None

    matching_status: str

    matched_transaction_id: Optional[str] = None

    source_record_number: Optional[int] = None

    source_file_name: Optional[str] = None

    source_batch_number: Optional[int] = None

    record_fingerprint: Optional[str] = None

    raw_data: Optional[dict[str, Any]] = None

    additional_data: Optional[dict[str, Any]] = None

    extracted_at: Optional[datetime] = None

    standardised_at: Optional[datetime] = None

    processed_at: Optional[datetime] = None

    created_at: datetime

    updated_at: datetime


class TransactionListResponse(BaseModel):
    total: int

    skip: int

    limit: int

    items: list[TransactionResponse]


class TransactionMatchResponse(BaseModel):
    transaction_id: str

    matched_transaction_id: str

    matching_score: float = Field(
        ge=0,
        le=1
    )

    matching_rule_id: Optional[str] = None

    matching_status: str

    matched_at: Optional[datetime] = None


class TransactionStatisticsResponse(BaseModel):
    total_transactions: int

    matched_count: int = 0

    unmatched_count: int = 0

    exception_count: int = 0

    pending_count: int = 0

    invalid_count: int = 0

    duplicate_count: int = 0

    total_amount: Optional[Decimal] = None