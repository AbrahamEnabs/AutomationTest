from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)


class MatchingCondition(BaseModel):
    field: str = Field(
        ...,
        min_length=1,
        description="Transaction field to evaluate."
    )

    operator: str = Field(
        default="equals",
        description="Comparison operator."
    )

    value: Optional[Any] = None

    tolerance: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    tolerance_days: Optional[int] = Field(
        default=None,
        ge=0
    )

    case_sensitive: bool = True

    @field_validator("operator")
    @classmethod
    def validate_operator(cls, value):
        allowed = {
            "equals",
            "not_equals",
            "greater_than",
            "greater_than_or_equal",
            "less_than",
            "less_than_or_equal",
            "in",
            "not_in",
            "contains",
            "starts_with",
            "ends_with",
            "between",
            "exists",
            "not_exists"
        }

        value = value.strip().lower()

        if value not in allowed:
            raise ValueError(
                f"Unsupported operator: {value}"
            )

        return value


class MatchingRuleBase(BaseModel):
    name: str = Field(
        ...,
        min_length=2,
        max_length=150
    )

    description: Optional[str] = None

    rule_type: str = Field(
        default="EXACT"
    )

    priority: int = Field(
        default=100,
        ge=1
    )

    enabled: bool = True

    conditions: list[MatchingCondition] = Field(
        ...,
        min_length=1
    )

    condition_logic: str = Field(
        default="AND",
        description="How multiple conditions are combined."
    )

    amount_tolerance: Optional[Decimal] = Field(
        default=Decimal("0.00"),
        ge=0
    )

    date_tolerance_days: int = Field(
        default=0,
        ge=0
    )

    matching_score_threshold: float = Field(
        default=1.0,
        ge=0,
        le=1
    )

    allow_partial_match: bool = False

    configuration: dict[str, Any] = Field(
        default_factory=dict
    )

    @field_validator("rule_type")
    @classmethod
    def validate_rule_type(cls, value):
        allowed = {
            "EXACT",
            "TOLERANCE",
            "FUZZY",
            "COMPOSITE",
            "CUSTOM"
        }

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Rule type must be one of: {', '.join(sorted(allowed))}"
            )

        return value

    @field_validator("condition_logic")
    @classmethod
    def validate_condition_logic(cls, value):
        value = value.strip().upper()

        if value not in {"AND", "OR"}:
            raise ValueError(
                "Condition logic must be AND or OR."
            )

        return value

    @model_validator(mode="after")
    def validate_matching_configuration(self):
        if self.rule_type == "EXACT" and self.matching_score_threshold < 1:
            raise ValueError(
                "EXACT matching rules must use a matching score threshold of 1."
            )

        return self


class MatchingRuleCreate(MatchingRuleBase):
    reconciliation_id: Optional[str] = None

    created_by: Optional[str] = "SYSTEM"


class MatchingRuleUpdate(BaseModel):
    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    description: Optional[str] = None

    rule_type: Optional[str] = None

    priority: Optional[int] = Field(
        default=None,
        ge=1
    )

    enabled: Optional[bool] = None

    conditions: Optional[list[MatchingCondition]] = None

    condition_logic: Optional[str] = None

    amount_tolerance: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    date_tolerance_days: Optional[int] = Field(
        default=None,
        ge=0
    )

    matching_score_threshold: Optional[float] = Field(
        default=None,
        ge=0,
        le=1
    )

    allow_partial_match: Optional[bool] = None

    configuration: Optional[dict[str, Any]] = None


class MatchingRuleResponse(MatchingRuleBase):
    model_config = ConfigDict(from_attributes=True)

    id: str

    reconciliation_id: Optional[str] = None

    created_at: datetime

    updated_at: datetime


class MatchingRuleListResponse(BaseModel):
    total: int

    items: list[MatchingRuleResponse]