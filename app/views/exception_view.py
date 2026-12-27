from datetime import datetime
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


def _format_transaction(
    transaction: Any,
) -> Optional[dict]:

    if transaction is None:
        return None

    if isinstance(transaction, dict):
        return transaction

    return {
        "id": str(_get_value(transaction, "id")),
        "transaction_reference": _get_value(
            transaction,
            "transaction_reference",
        ),
        "amount": _get_value(transaction, "amount"),
        "currency": _get_value(transaction, "currency"),
        "transaction_date": _format_datetime(
            _get_value(transaction, "transaction_date")
        ),
    }


# ==========================================================
# EXCEPTION VIEW
# ==========================================================

def exception_view(
    exception: Any,
) -> dict:

    if exception is None:
        return {}

    return {
        "id": str(_get_value(exception, "id")),
        "reconciliation_id": str(
            _get_value(exception, "reconciliation_id")
        ),
        "reconciliation_run_id": str(
            _get_value(exception, "reconciliation_run_id")
        ),
        "exception_code": _get_value(
            exception,
            "exception_code",
        ),
        "description": _get_value(
            exception,
            "description",
        ),
        "severity": _get_value(
            exception,
            "severity",
        ),
        "status": _get_value(
            exception,
            "status",
        ),
        "transaction_reference": _get_value(
            exception,
            "transaction_reference",
        ),
        "source_a_transaction": _format_transaction(
            _get_value(exception, "source_a")
        ),
        "source_b_transaction": _format_transaction(
            _get_value(exception, "source_b")
        ),
        "source_a_record": _get_value(
            exception,
            "source_a_record",
        ),
        "source_b_record": _get_value(
            exception,
            "source_b_record",
        ),
        "details": _get_value(
            exception,
            "details",
        ),
        "context_data": _get_value(
            exception,
            "context_data",
        ),
        "assigned_to": _get_value(
            exception,
            "assigned_to",
        ),
        "resolution_reason": _get_value(
            exception,
            "resolution_reason",
        ),
        "resolution_reference": _get_value(
            exception,
            "resolution_reference",
        ),
        "detected_at": _format_datetime(
            _get_value(exception, "detected_at")
        ),
        "resolved_at": _format_datetime(
            _get_value(exception, "resolved_at")
        ),
        "closed_at": _format_datetime(
            _get_value(exception, "closed_at")
        ),
        "created_at": _format_datetime(
            _get_value(exception, "created_at")
        ),
        "updated_at": _format_datetime(
            _get_value(exception, "updated_at")
        ),
    }


# ==========================================================
# EXCEPTION COLLECTION VIEW
# ==========================================================

def exceptions_view(
    exceptions: list,
    total: Optional[int] = None,
) -> dict:

    return {
        "success": True,
        "total": total if total is not None else len(exceptions),
        "data": [
            exception_view(item)
            for item in exceptions
        ],
    }


# ==========================================================
# EXCEPTION HISTORY VIEW
# ==========================================================

def exception_history_view(
    history: list,
) -> dict:

    formatted_history = []

    for item in history:

        formatted_history.append({
            "id": str(_get_value(item, "id")),
            "exception_id": str(
                _get_value(item, "exception_id")
            ),
            "action": _get_value(item, "action"),
            "previous_status": _get_value(
                item,
                "previous_status",
            ),
            "new_status": _get_value(
                item,
                "new_status",
            ),
            "reason": _get_value(item, "reason"),
            "performed_by": _get_value(
                item,
                "performed_by",
            ),
            "created_at": _format_datetime(
                _get_value(item, "created_at")
            ),
        })

    return {
        "success": True,
        "total": len(formatted_history),
        "data": formatted_history,
    }


# ==========================================================
# EXCEPTION RESOLUTION RESPONSE
# ==========================================================

def exception_resolution_view(
    exception: Any,
) -> dict:

    return {
        "success": True,
        "message": "Exception resolution processed successfully.",
        "data": exception_view(exception),
    }


# ==========================================================
# EXCEPTION STATISTICS VIEW
# ==========================================================

def exception_statistics_view(
    statistics: dict,
) -> dict:

    return {
        "success": True,
        "data": {
            "total": statistics.get("total", 0),
            "open": statistics.get("open", 0),
            "pending": statistics.get("pending", 0),
            "investigating": statistics.get(
                "investigating",
                0,
            ),
            "escalated": statistics.get("escalated", 0),
            "resolved": statistics.get("resolved", 0),
            "rejected": statistics.get("rejected", 0),
            "closed": statistics.get("closed", 0),
            "by_severity": statistics.get(
                "by_severity",
                {},
            ),
            "by_exception_code": statistics.get(
                "by_exception_code",
                {},
            ),
        },
    }