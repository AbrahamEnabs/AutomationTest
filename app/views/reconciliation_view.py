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


# ==========================================================
# RECONCILIATION CONFIGURATION VIEW
# ==========================================================

def reconciliation_view(
    reconciliation: Any,
) -> dict:

    if reconciliation is None:
        return {}

    return {
        "id": str(_get_value(reconciliation, "id")),
        "name": _get_value(reconciliation, "name"),
        "code": _get_value(reconciliation, "code"),
        "description": _get_value(
            reconciliation,
            "description",
        ),
        "source_a_id": str(
            _get_value(reconciliation, "source_a_id")
        ),
        "source_b_id": str(
            _get_value(reconciliation, "source_b_id")
        ),
        "is_active": _get_value(
            reconciliation,
            "is_active",
        ),
        "matching_rule_id": str(
            _get_value(reconciliation, "matching_rule_id")
        ),
        "reconciliation_window": _get_value(
            reconciliation,
            "reconciliation_window",
        ),
        "created_at": _format_datetime(
            _get_value(reconciliation, "created_at")
        ),
        "updated_at": _format_datetime(
            _get_value(reconciliation, "updated_at")
        ),
    }


# ==========================================================
# RECONCILIATION COLLECTION VIEW
# ==========================================================

def reconciliations_view(
    reconciliations: list,
) -> dict:

    return {
        "success": True,
        "total": len(reconciliations),
        "data": [
            reconciliation_view(item)
            for item in reconciliations
        ],
    }


# ==========================================================
# RECONCILIATION RUN VIEW
# ==========================================================

def reconciliation_run_view(
    run: Any,
) -> dict:

    if run is None:
        return {}

    return {
        "id": str(_get_value(run, "id")),
        "reconciliation_id": str(
            _get_value(run, "reconciliation_id")
        ),
        "run_number": _get_value(run, "run_number"),
        "status": _get_value(run, "status"),
        "initiated_by": _get_value(
            run,
            "initiated_by",
        ),
        "started_at": _format_datetime(
            _get_value(run, "started_at")
        ),
        "completed_at": _format_datetime(
            _get_value(run, "completed_at")
        ),
        "total_source_a": _get_value(
            run,
            "total_source_a",
            0,
        ),
        "total_source_b": _get_value(
            run,
            "total_source_b",
            0,
        ),
        "matched_count": _get_value(
            run,
            "matched_count",
            0,
        ),
        "unmatched_source_a": _get_value(
            run,
            "unmatched_source_a",
            0,
        ),
        "unmatched_source_b": _get_value(
            run,
            "unmatched_source_b",
            0,
        ),
        "exception_count": _get_value(
            run,
            "exception_count",
            0,
        ),
        "error_message": _get_value(
            run,
            "error_message",
        ),
        "created_at": _format_datetime(
            _get_value(run, "created_at")
        ),
    }


# ==========================================================
# RECONCILIATION RUN COLLECTION
# ==========================================================

def reconciliation_runs_view(
    runs: list,
) -> dict:

    return {
        "success": True,
        "total": len(runs),
        "data": [
            reconciliation_run_view(run)
            for run in runs
        ],
    }


# ==========================================================
# RECONCILIATION RESULT VIEW
# ==========================================================

def reconciliation_result_view(
    result: Any,
) -> dict:

    if result is None:
        return {}

    return {
        "matched_count": _get_value(
            result,
            "matched_count",
            0,
        ),
        "unmatched_source_a_count": _get_value(
            result,
            "unmatched_source_a_count",
            0,
        ),
        "unmatched_source_b_count": _get_value(
            result,
            "unmatched_source_b_count",
            0,
        ),
        "exception_count": _get_value(
            result,
            "exception_count",
            0,
        ),
        "duplicate_count": _get_value(
            result,
            "duplicate_count",
            0,
        ),
        "potential_match_count": _get_value(
            result,
            "potential_match_count",
            0,
        ),
        "invalid_record_count": _get_value(
            result,
            "invalid_record_count",
            0,
        ),
    }


# ==========================================================
# RECONCILIATION SUMMARY VIEW
# ==========================================================

def reconciliation_summary_view(
    summary: dict,
) -> dict:

    return {
        "success": True,
        "data": {
            "total_transactions": summary.get(
                "total_transactions",
                0,
            ),
            "matched_transactions": summary.get(
                "matched_transactions",
                0,
            ),
            "unmatched_transactions": summary.get(
                "unmatched_transactions",
                0,
            ),
            "exceptions": summary.get(
                "exceptions",
                0,
            ),
            "matching_rate": summary.get(
                "matching_rate",
                0,
            ),
            "reconciliation_status": summary.get(
                "reconciliation_status",
            ),
        },
    }