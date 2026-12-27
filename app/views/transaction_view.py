from datetime import datetime
from decimal import Decimal
from typing import Any, Optional


# ==========================================================
# INTERNAL HELPERS
# ==========================================================

def _get_value(
    obj: Any,
    field: str,
    default: Any = None,
) -> Any:

    if isinstance(obj, dict):
        return obj.get(field, default)

    return getattr(obj, field, default)


def _format_datetime(
    value: Any,
) -> Optional[str]:

    if value is None:
        return None

    if isinstance(value, datetime):
        return value.isoformat()

    return str(value)


def _format_decimal(
    value: Any,
) -> Optional[str]:

    if value is None:
        return None

    if isinstance(value, Decimal):
        return format(value, "f")

    return str(value)


# ==========================================================
# TRANSACTION VIEW
# ==========================================================

def transaction_view(
    transaction: Any,
) -> dict:

    if transaction is None:
        return {}

    return {
        "id": str(_get_value(transaction, "id")),
        "reconciliation_id": str(
            _get_value(transaction, "reconciliation_id")
        ),
        "reconciliation_run_id": str(
            _get_value(transaction, "reconciliation_run_id")
        ),
        "data_source_id": str(
            _get_value(transaction, "data_source_id")
        ),
        "transaction_reference": _get_value(
            transaction,
            "transaction_reference",
        ),
        "external_reference": _get_value(
            transaction,
            "external_reference",
        ),
        "amount": _format_decimal(
            _get_value(transaction, "amount")
        ),
        "currency": _get_value(
            transaction,
            "currency",
        ),
        "transaction_date": _format_datetime(
            _get_value(transaction, "transaction_date")
        ),
        "value_date": _format_datetime(
            _get_value(transaction, "value_date")
        ),
        "description": _get_value(
            transaction,
            "description",
        ),
        "transaction_type": _get_value(
            transaction,
            "transaction_type",
        ),
        "status": _get_value(
            transaction,
            "status",
        ),
        "matching_status": _get_value(
            transaction,
            "matching_status",
        ),
        "matched_transaction_id": str(
            _get_value(transaction, "matched_transaction_id")
        ),
        "is_duplicate": _get_value(
            transaction,
            "is_duplicate",
            False,
        ),
        "is_valid": _get_value(
            transaction,
            "is_valid",
            True,
        ),
        "created_at": _format_datetime(
            _get_value(transaction, "created_at")
        ),
        "updated_at": _format_datetime(
            _get_value(transaction, "updated_at")
        ),
    }


# ==========================================================
# TRANSACTION COLLECTION VIEW
# ==========================================================

def transactions_view(
    transactions: list,
    total: Optional[int] = None,
) -> dict:

    return {
        "success": True,
        "total": total if total is not None else len(transactions),
        "data": [
            transaction_view(transaction)
            for transaction in transactions
        ],
    }


# ==========================================================
# TRANSACTION CREATION RESPONSE
# ==========================================================

def transaction_created_view(
    transaction: Any,
) -> dict:

    return {
        "success": True,
        "message": "Transaction created successfully.",
        "data": transaction_view(transaction),
    }


# ==========================================================
# TRANSACTION UPDATE RESPONSE
# ==========================================================

def transaction_updated_view(
    transaction: Any,
) -> dict:

    return {
        "success": True,
        "message": "Transaction updated successfully.",
        "data": transaction_view(transaction),
    }


# ==========================================================
# MATCHED TRANSACTION VIEW
# ==========================================================

def matched_transaction_view(
    transaction_a: Any,
    transaction_b: Any,
    match_details: Optional[dict] = None,
) -> dict:

    return {
        "success": True,
        "data": {
            "source_a": transaction_view(transaction_a),
            "source_b": transaction_view(transaction_b),
            "match_details": match_details or {},
        },
    }


# ==========================================================
# TRANSACTION STATISTICS VIEW
# ==========================================================

def transaction_statistics_view(
    statistics: dict,
) -> dict:

    return {
        "success": True,
        "data": {
            "total": statistics.get("total", 0),
            "matched": statistics.get("matched", 0),
            "unmatched": statistics.get("unmatched", 0),
            "duplicates": statistics.get("duplicates", 0),
            "invalid": statistics.get("invalid", 0),
            "pending": statistics.get("pending", 0),
            "total_amount": statistics.get(
                "total_amount",
                "0.00",
            ),
            "matched_amount": statistics.get(
                "matched_amount",
                "0.00",
            ),
            "unmatched_amount": statistics.get(
                "unmatched_amount",
                "0.00",
            ),
        },
    }