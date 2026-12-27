from datetime import datetime
from typing import Any, Optional


# ==========================================================
# INTERNAL HELPERS
# ==========================================================

SENSITIVE_FIELDS = {
    "password",
    "secret",
    "token",
    "api_key",
    "access_key",
    "private_key",
    "client_secret",
    "connection_string",
    "credentials",
}


def _get_value(
    obj: Any,
    field: str,
    default: Any = None,
) -> Any:

    if isinstance(obj, dict):
        return obj.get(field, default)

    return getattr(obj, field, default)


def _sanitize_config(
    config: Optional[dict],
) -> dict:

    if not isinstance(config, dict):
        return {}

    sanitized = {}

    for key, value in config.items():

        normalized_key = key.lower()

        if any(
            sensitive in normalized_key
            for sensitive in SENSITIVE_FIELDS
        ):
            sanitized[key] = "***REDACTED***"
        else:
            sanitized[key] = value

    return sanitized


# ==========================================================
# DATA SOURCE VIEW
# ==========================================================

def data_source_view(
    source: Any,
) -> dict:

    if source is None:
        return {}

    return {
        "id": str(_get_value(source, "id")),
        "name": _get_value(source, "name"),
        "description": _get_value(source, "description"),
        "source_type": _get_value(source, "source_type"),
        "source_identifier": _get_value(
            source,
            "source_identifier",
        ),
        "is_active": _get_value(source, "is_active"),
        "status": _get_value(source, "status"),
        "connection_status": _get_value(
            source,
            "connection_status",
        ),
        "last_connection_test": _format_datetime(
            _get_value(source, "last_connection_test")
        ),
        "last_successful_extraction": _format_datetime(
            _get_value(source, "last_successful_extraction")
        ),
        "last_error": _get_value(source, "last_error"),
        "default_batch_size": _get_value(
            source,
            "default_batch_size",
        ),
        "environment": _get_value(source, "environment"),
        "created_at": _format_datetime(
            _get_value(source, "created_at")
        ),
        "updated_at": _format_datetime(
            _get_value(source, "updated_at")
        ),
        "connection_config": _sanitize_config(
            _get_value(source, "connection_config", {})
        ),
    }


def _format_datetime(
    value: Any,
) -> Optional[str]:

    if value is None:
        return None

    if isinstance(value, datetime):
        return value.isoformat()

    return str(value)


# ==========================================================
# DATA SOURCE COLLECTION VIEW
# ==========================================================

def data_sources_view(
    sources: list,
) -> dict:

    return {
        "success": True,
        "total": len(sources),
        "data": [
            data_source_view(source)
            for source in sources
        ],
    }


# ==========================================================
# DATA SOURCE CREATION RESPONSE
# ==========================================================

def data_source_created_view(
    source: Any,
) -> dict:

    return {
        "success": True,
        "message": "Data source created successfully.",
        "data": data_source_view(source),
    }


# ==========================================================
# CONNECTION TEST RESPONSE
# ==========================================================

def connection_test_view(
    result: dict,
) -> dict:

    return {
        "success": bool(result.get("success", False)),
        "message": result.get(
            "message",
            "Connection test completed.",
        ),
        "data": {
            "connected": result.get("connected", False),
            "source_id": result.get("source_id"),
            "source_name": result.get("source_name"),
            "tested_at": result.get("tested_at"),
        },
    }


# ==========================================================
# DATA SOURCE UPDATE RESPONSE
# ==========================================================

def data_source_updated_view(
    source: Any,
) -> dict:

    return {
        "success": True,
        "message": "Data source updated successfully.",
        "data": data_source_view(source),
    }


# ==========================================================
# DATA SOURCE DELETION RESPONSE
# ==========================================================

def data_source_deleted_view(
    source_id: str,
) -> dict:

    return {
        "success": True,
        "message": "Data source deleted successfully.",
        "data": {
            "source_id": str(source_id),
        },
    }