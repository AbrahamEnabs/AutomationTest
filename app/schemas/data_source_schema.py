from datetime import datetime
from typing import Any, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)


class DataSourceBase(BaseModel):
    name: str = Field(
        ...,
        min_length=2,
        max_length=150,
        description="Name of the data source."
    )

    description: Optional[str] = Field(
        default=None,
        max_length=500
    )

    source_type: str = Field(
        ...,
        description="Type of data source: SQL_SERVER, ORACLE, POSTGRESQL, MYSQL, CSV or EXCEL."
    )

    source_identifier: Optional[str] = Field(
        default=None,
        max_length=255
    )

    connection_config: dict[str, Any] = Field(
        default_factory=dict
    )

    extraction_config: dict[str, Any] = Field(
        default_factory=dict
    )

    default_batch_size: int = Field(
        default=100_000,
        ge=1,
        le=1_000_000
    )

    owner: Optional[str] = Field(
        default=None,
        max_length=150
    )

    environment: Optional[str] = Field(
        default="DEVELOPMENT",
        max_length=50
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):
        return value.strip()

    @field_validator("source_type")
    @classmethod
    def validate_source_type(cls, value):
        allowed_types = {
            "SQL_SERVER",
            "ORACLE",
            "POSTGRESQL",
            "MYSQL",
            "CSV",
            "EXCEL"
        }

        value = value.strip().upper()

        if value not in allowed_types:
            raise ValueError(
                f"Unsupported source type. Allowed types: {', '.join(sorted(allowed_types))}"
            )

        return value

    @field_validator("environment")
    @classmethod
    def validate_environment(cls, value):
        if value is None:
            return value

        allowed = {
            "DEVELOPMENT",
            "TESTING",
            "STAGING",
            "PRODUCTION"
        }

        value = value.strip().upper()

        if value not in allowed:
            raise ValueError(
                f"Environment must be one of: {', '.join(sorted(allowed))}"
            )

        return value


class DataSourceCreate(DataSourceBase):
    pass


class DataSourceUpdate(BaseModel):
    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=150
    )

    description: Optional[str] = None

    source_identifier: Optional[str] = None

    connection_config: Optional[dict[str, Any]] = None

    extraction_config: Optional[dict[str, Any]] = None

    default_batch_size: Optional[int] = Field(
        default=None,
        ge=1,
        le=1_000_000
    )

    owner: Optional[str] = None

    environment: Optional[str] = None

    is_active: Optional[bool] = None


class DataSourceResponse(DataSourceBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    is_active: bool
    status: str
    connection_status: Optional[str] = None

    last_connection_test: Optional[datetime] = None

    last_successful_extraction: Optional[datetime] = None

    last_error: Optional[str] = None

    created_at: datetime
    updated_at: datetime


class DataSourceConnectionTestResponse(BaseModel):
    success: bool

    message: str

    source_id: str

    tested_at: datetime

    details: Optional[dict[str, Any]] = None


class DataSourceListResponse(BaseModel):
    total: int
    skip: int
    limit: int

    items: list[DataSourceResponse]