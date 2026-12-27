import secrets
import uuid

from datetime import datetime, timezone


# ==========================================================
# UUID GENERATION
# ==========================================================

def generate_uuid() -> str:
    """
    Generates a UUID4 identifier.
    """

    return str(uuid.uuid4())


def generate_short_uuid(
    length: int = 12,
) -> str:

    if length < 4 or length > 32:
        raise ValueError(
            "UUID length must be between 4 and 32."
        )

    return uuid.uuid4().hex[:length]


# ==========================================================
# ENTITY IDENTIFIERS
# ==========================================================

def generate_reconciliation_id() -> str:

    return f"RECON-{uuid.uuid4().hex.upper()}"


def generate_reconciliation_run_id() -> str:

    return f"RUN-{uuid.uuid4().hex.upper()}"


def generate_transaction_id() -> str:

    return f"TXN-{uuid.uuid4().hex.upper()}"


def generate_exception_id() -> str:

    return f"EXC-{uuid.uuid4().hex.upper()}"


def generate_data_source_id() -> str:

    return f"SRC-{uuid.uuid4().hex.upper()}"


def generate_batch_id() -> str:

    return f"BATCH-{uuid.uuid4().hex.upper()}"


def generate_matching_rule_id() -> str:

    return f"RULE-{uuid.uuid4().hex.upper()}"


def generate_audit_id() -> str:

    return f"AUDIT-{uuid.uuid4().hex.upper()}"


# ==========================================================
# HUMAN-READABLE REFERENCES
# ==========================================================

def generate_reference(
    prefix: str,
    length: int = 12,
) -> str:

    if not prefix or not prefix.strip():
        raise ValueError(
            "Reference prefix cannot be empty."
        )

    if length < 6 or length > 32:
        raise ValueError(
            "Reference length must be between 6 and 32."
        )

    random_part = secrets.token_hex(
        (length + 1) // 2
    )[:length].upper()

    return (
        f"{prefix.upper()}-{random_part}"
    )


# ==========================================================
# TIME-BASED IDENTIFIERS
# ==========================================================

def generate_timestamp_id(
    prefix: str = "ID",
) -> str:

    timestamp = datetime.now(
        timezone.utc
    ).strftime("%Y%m%d%H%M%S%f")

    random_part = secrets.token_hex(
        4
    ).upper()

    return (
        f"{prefix.upper()}-{timestamp}-{random_part}"
    )


# ==========================================================
# IDEMPOTENCY KEY
# ==========================================================

def generate_idempotency_key(
    entity_type: str,
    entity_reference: str,
) -> str:
    """
    Creates a deterministic key for the supplied
    entity type and reference.

    The same inputs always generate the same key.
    """

    if not entity_type or not entity_reference:
        raise ValueError(
            "Entity type and reference are required."
        )

    raw_value = (
        f"{entity_type.strip().lower()}:"
        f"{entity_reference.strip()}"
    )

    return str(
        uuid.uuid5(
            uuid.NAMESPACE_URL,
            raw_value,
        )
    )