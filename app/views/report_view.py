from datetime import datetime
from typing import Any, Optional


# ==========================================================
# INTERNAL HELPERS
# ==========================================================

def _format_datetime(
    value: Any,
) -> Optional[str]:

    if value is None:
        return None

    if isinstance(value, datetime):
        return value.isoformat()

    return str(value)


# ==========================================================
# REPORT METADATA VIEW
# ==========================================================

def report_metadata_view(
    report: dict,
) -> dict:

    return {
        "success": True,
        "data": {
            "report_id": report.get("report_id"),
            "report_name": report.get("report_name"),
            "report_type": report.get("report_type"),
            "reconciliation_id": report.get(
                "reconciliation_id"
            ),
            "reconciliation_run_id": report.get(
                "reconciliation_run_id"
            ),
            "generated_at": _format_datetime(
                report.get("generated_at")
            ),
            "generated_by": report.get("generated_by"),
            "format": report.get("format"),
            "record_count": report.get("record_count", 0),
        },
    }


# ==========================================================
# RECONCILIATION REPORT VIEW
# ==========================================================

def reconciliation_report_view(
    report: dict,
) -> dict:

    return {
        "success": True,
        "data": {
            "reconciliation": report.get(
                "reconciliation",
                {},
            ),
            "summary": report.get(
                "summary",
                {},
            ),
            "matched_transactions": report.get(
                "matched_transactions",
                [],
            ),
            "unmatched_source_a": report.get(
                "unmatched_source_a",
                [],
            ),
            "unmatched_source_b": report.get(
                "unmatched_source_b",
                [],
            ),
            "exceptions": report.get(
                "exceptions",
                [],
            ),
            "generated_at": _format_datetime(
                report.get("generated_at")
            ),
        },
    }


# ==========================================================
# EXCEPTION REPORT VIEW
# ==========================================================

def exception_report_view(
    exceptions: list,
) -> dict:

    return {
        "success": True,
        "total": len(exceptions),
        "data": exceptions,
    }


# ==========================================================
# MATCHED TRANSACTION REPORT VIEW
# ==========================================================

def matched_transactions_report_view(
    transactions: list,
) -> dict:

    return {
        "success": True,
        "total": len(transactions),
        "data": transactions,
    }


# ==========================================================
# UNMATCHED TRANSACTION REPORT VIEW
# ==========================================================

def unmatched_transactions_report_view(
    transactions: list,
) -> dict:

    return {
        "success": True,
        "total": len(transactions),
        "data": transactions,
    }


# ==========================================================
# OPERATIONAL DASHBOARD VIEW
# ==========================================================

def dashboard_report_view(
    statistics: dict,
) -> dict:

    return {
        "success": True,
        "data": {
            "total_reconciliations": statistics.get(
                "total_reconciliations",
                0,
            ),
            "completed_reconciliations": statistics.get(
                "completed_reconciliations",
                0,
            ),
            "failed_reconciliations": statistics.get(
                "failed_reconciliations",
                0,
            ),
            "running_reconciliations": statistics.get(
                "running_reconciliations",
                0,
            ),
            "total_transactions": statistics.get(
                "total_transactions",
                0,
            ),
            "matched_transactions": statistics.get(
                "matched_transactions",
                0,
            ),
            "unmatched_transactions": statistics.get(
                "unmatched_transactions",
                0,
            ),
            "total_exceptions": statistics.get(
                "total_exceptions",
                0,
            ),
            "open_exceptions": statistics.get(
                "open_exceptions",
                0,
            ),
            "resolved_exceptions": statistics.get(
                "resolved_exceptions",
                0,
            ),
            "matching_rate": statistics.get(
                "matching_rate",
                0,
            ),
        },
    }


# ==========================================================
# REPORT GENERATION RESPONSE
# ==========================================================

def report_generated_view(
    report_id: str,
    report_format: str,
    download_url: Optional[str] = None,
) -> dict:

    return {
        "success": True,
        "message": "Report generated successfully.",
        "data": {
            "report_id": report_id,
            "format": report_format,
            "download_url": download_url,
        },
    }