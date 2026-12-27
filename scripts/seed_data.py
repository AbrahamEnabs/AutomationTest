import argparse
import logging
import sys
import uuid

from pathlib import Path

from sqlalchemy import inspect, select
from sqlalchemy.exc import SQLAlchemyError


# ==========================================================
# IMPORT CONFIGURATION
# ==========================================================

BACKEND_DIR = Path(__file__).resolve().parents[1]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))


from app.database.session import SessionLocal

from app.models.data_source import DataSource
from app.models.reconciliation import Reconciliation
from app.models.matching_rule import MatchingRule


# ==========================================================
# LOGGING CONFIGURATION
# ==========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("reconx.seed_data")


# ==========================================================
# SAMPLE DATA SOURCE CONFIGURATION
# ==========================================================

SOURCE_A_DATA = {
    "name": "ReconX Internal Ledger",
    "description": (
        "Sample internal banking ledger for reconciliation testing."
    ),
    "source_type": "postgresql",
    "source_identifier": "INTERNAL_LEDGER",
    "is_active": True,
    "status": "active",
    "connection_status": "not_tested",
    "default_batch_size": 100000,
    "environment": "development",
    "connection_config": {
        "host": "localhost",
        "port": 5432,
        "database": "reconx_test",
        "schema": "public",
        "table": "internal_transactions",
        "username": "development_user",
        "password": "CHANGE_ME",
    },
}


SOURCE_B_DATA = {
    "name": "ReconX External Processor",
    "description": (
        "Sample external payment processor transaction source."
    ),
    "source_type": "csv",
    "source_identifier": "EXTERNAL_PROCESSOR",
    "is_active": True,
    "status": "active",
    "connection_status": "not_tested",
    "default_batch_size": 100000,
    "environment": "development",
    "connection_config": {
        "file_path": "test_data/source_b_transactions.csv",
        "encoding": "utf-8",
        "delimiter": ",",
        "has_header": True,
    },
}


# ==========================================================
# SAMPLE MATCHING RULE
# ==========================================================

MATCHING_RULE_DATA = {
    "name": "Default Transaction Matching Rule",
    "description": (
        "Matches transactions using reference, amount, "
        "currency and transaction date."
    ),
    "is_active": True,
    "priority": 1,
    "conditions": [
        {
            "field": "transaction_reference",
            "operator": "equals",
            "target_field": "transaction_reference",
        },
        {
            "field": "amount",
            "operator": "equals",
            "target_field": "amount",
        },
        {
            "field": "currency",
            "operator": "equals",
            "target_field": "currency",
        },
    ],
}


# ==========================================================
# MODEL FIELD INSPECTION
# ==========================================================

def get_model_columns(model) -> dict:

    mapper = inspect(model)

    return {
        column.key: column
        for column in mapper.columns
    }


# ==========================================================
# VALUE COERCION
# ==========================================================

def coerce_value(
    column,
    value,
):

    if value is None:
        return None

    python_type = column.type.python_type

    if python_type is uuid.UUID:

        if isinstance(value, uuid.UUID):
            return value

        return uuid.UUID(str(value))

    if python_type is bool:
        return bool(value)

    if python_type is int:
        return int(value)

    if python_type is str:
        return str(value)

    if python_type is dict:
        return value

    return value


# ==========================================================
# MODEL OBJECT CONSTRUCTION
# ==========================================================

def build_model_object(
    model,
    values: dict,
):

    columns = get_model_columns(model)

    valid_values = {}

    for field, value in values.items():

        if field not in columns:
            continue

        column = columns[field]

        valid_values[field] = coerce_value(
            column,
            value,
        )

    return model(**valid_values)


# ==========================================================
# REQUIRED FIELD VALIDATION
# ==========================================================

def validate_required_fields(
    model,
    obj,
) -> None:

    mapper = inspect(model)

    missing_fields = []

    for column in mapper.columns:

        if column.primary_key:
            continue

        if column.nullable:
            continue

        if column.default is not None:
            continue

        if column.server_default is not None:
            continue

        if column.foreign_keys:
            continue

        value = getattr(
            obj,
            column.key,
            None,
        )

        if value is None:

            missing_fields.append(
                column.key
            )

    if missing_fields:

        raise ValueError(
            f"{model.__name__} has missing required fields: "
            f"{missing_fields}. "
            "Review the model definition and update the seed values."
        )


# ==========================================================
# GENERIC EXISTING RECORD LOOKUP
# ==========================================================

def find_by_name(
    db,
    model,
    name: str,
):

    columns = get_model_columns(model)

    if "name" not in columns:
        raise ValueError(
            f"{model.__name__} does not contain a name column."
        )

    statement = select(model).where(
        getattr(model, "name") == name
    )

    return db.execute(
        statement
    ).scalar_one_or_none()


# ==========================================================
# CREATE DATA SOURCE
# ==========================================================

def seed_data_source(
    db,
    source_data: dict,
):

    existing = find_by_name(
        db,
        DataSource,
        source_data["name"],
    )

    if existing:

        logger.info(
            "Data source already exists: %s",
            source_data["name"],
        )

        return existing

    source = build_model_object(
        DataSource,
        source_data,
    )

    validate_required_fields(
        DataSource,
        source,
    )

    db.add(source)
    db.flush()

    logger.info(
        "Created data source: %s",
        source_data["name"],
    )

    return source


# ==========================================================
# CREATE MATCHING RULE
# ==========================================================

def seed_matching_rule(
    db,
):

    existing = find_by_name(
        db,
        MatchingRule,
        MATCHING_RULE_DATA["name"],
    )

    if existing:

        logger.info(
            "Matching rule already exists."
        )

        return existing

    rule = build_model_object(
        MatchingRule,
        MATCHING_RULE_DATA,
    )

    validate_required_fields(
        MatchingRule,
        rule,
    )

    db.add(rule)
    db.flush()

    logger.info(
        "Created default matching rule."
    )

    return rule


# ==========================================================
# CREATE RECONCILIATION CONFIGURATION
# ==========================================================

def seed_reconciliation(
    db,
    source_a,
    source_b,
    matching_rule=None,
):

    reconciliation_name = (
        "ReconX Sample Bank Reconciliation"
    )

    existing = find_by_name(
        db,
        Reconciliation,
        reconciliation_name,
    )

    if existing:

        logger.info(
            "Sample reconciliation already exists."
        )

        return existing

    reconciliation_data = {
        "name": reconciliation_name,
        "code": "RECONX-SAMPLE-001",
        "description": (
            "Sample reconciliation between an internal "
            "bank ledger and an external processor."
        ),
        "source_a_id": source_a.id,
        "source_b_id": source_b.id,
        "is_active": True,
    }

    if matching_rule is not None:
        reconciliation_data["matching_rule_id"] = (
            matching_rule.id
        )

    reconciliation = build_model_object(
        Reconciliation,
        reconciliation_data,
    )

    validate_required_fields(
        Reconciliation,
        reconciliation,
    )

    db.add(reconciliation)
    db.flush()

    logger.info(
        "Created sample reconciliation."
    )

    return reconciliation


# ==========================================================
# MAIN SEEDING FUNCTION
# ==========================================================

def seed_database():

    db = SessionLocal()

    try:

        logger.info(
            "Starting ReconX database seeding."
        )

        # Create the two sample sources.

        source_a = seed_data_source(
            db,
            SOURCE_A_DATA,
        )

        source_b = seed_data_source(
            db,
            SOURCE_B_DATA,
        )

        # Create matching rule.

        matching_rule = seed_matching_rule(
            db,
        )

        # Create reconciliation configuration.

        reconciliation = seed_reconciliation(
            db,
            source_a,
            source_b,
            matching_rule,
        )

        db.commit()

        logger.info(
            "ReconX database seeding completed successfully."
        )

        return {
            "source_a_id": str(source_a.id),
            "source_b_id": str(source_b.id),
            "matching_rule_id": str(matching_rule.id),
            "reconciliation_id": str(reconciliation.id),
        }

    except Exception:

        db.rollback()

        logger.exception(
            "ReconX database seeding failed."
        )

        raise

    finally:

        db.close()


# ==========================================================
# COMMAND LINE INTERFACE
# ==========================================================

def main():

    parser = argparse.ArgumentParser(
        description="ReconX Development Database Seeder"
    )

    parser.parse_args()

    try:

        result = seed_database()

        print("\nRECONX SEEDING COMPLETED")
        print("=" * 50)

        for key, value in result.items():
            print(f"{key}: {value}")

    except (SQLAlchemyError, ValueError):

        sys.exit(1)


if __name__ == "__main__":
    main()