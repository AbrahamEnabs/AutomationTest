from decimal import (
    Decimal,
    InvalidOperation,
    ROUND_HALF_UP,
    ROUND_HALF_EVEN,
    ROUND_DOWN,
    ROUND_UP,
    localcontext,
)
from typing import Optional, Union


NumericInput = Union[
    str,
    int,
    float,
    Decimal,
]


# ==========================================================
# DEFAULT CONFIGURATION
# ==========================================================

DEFAULT_PRECISION = 2

DEFAULT_ROUNDING = ROUND_HALF_UP

DEFAULT_CURRENCY_PRECISION = {
    "NGN": 2,
    "USD": 2,
    "EUR": 2,
    "GBP": 2,
    "GHS": 2,
    "KES": 2,
    "ZAR": 2,
    "JPY": 0,
    "KRW": 0,
    "BHD": 3,
    "KWD": 3,
    "OMR": 3,
}


# ==========================================================
# DECIMAL CONVERSION
# ==========================================================

def to_decimal(
    value: NumericInput,
    default: Optional[Decimal] = None,
) -> Decimal:

    if value is None:

        if default is not None:
            return default

        raise ValueError(
            "Cannot convert None to Decimal."
        )

    if isinstance(value, bool):
        raise TypeError(
            "Boolean values are not valid monetary amounts."
        )

    if isinstance(value, Decimal):

        if not value.is_finite():
            raise ValueError(
                "Decimal value must be finite."
            )

        return value

    try:

        result = Decimal(str(value).strip())

        if not result.is_finite():
            raise ValueError(
                "Amount must be finite."
            )

        return result

    except (InvalidOperation, ValueError, AttributeError) as exc:

        raise ValueError(
            f"Invalid decimal value: {value}"
        ) from exc


# ==========================================================
# DECIMAL NORMALIZATION
# ==========================================================

def quantize_amount(
    value: NumericInput,
    precision: int = DEFAULT_PRECISION,
    rounding=DEFAULT_ROUNDING,
) -> Decimal:

    if precision < 0:
        raise ValueError(
            "Precision cannot be negative."
        )

    amount = to_decimal(value)

    quantum = Decimal("1").scaleb(-precision)

    with localcontext() as context:

        context.prec = max(
            28,
            len(amount.as_tuple().digits) + precision + 5,
        )

        return amount.quantize(
            quantum,
            rounding=rounding,
        )


def normalize_amount(
    value: NumericInput,
    precision: int = DEFAULT_PRECISION,
) -> Decimal:

    return quantize_amount(
        value,
        precision=precision,
    )


def normalize_currency_amount(
    value: NumericInput,
    currency: str,
) -> Decimal:

    currency = currency.upper().strip()

    precision = DEFAULT_CURRENCY_PRECISION.get(
        currency,
        DEFAULT_PRECISION,
    )

    return quantize_amount(
        value,
        precision=precision,
    )


# ==========================================================
# FINANCIAL CALCULATIONS
# ==========================================================

def add_amounts(
    *values: NumericInput,
) -> Decimal:

    result = Decimal("0")

    for value in values:
        result += to_decimal(value)

    return result


def subtract_amounts(
    amount_a: NumericInput,
    amount_b: NumericInput,
) -> Decimal:

    return (
        to_decimal(amount_a)
        - to_decimal(amount_b)
    )


def multiply_amounts(
    amount_a: NumericInput,
    amount_b: NumericInput,
) -> Decimal:

    return (
        to_decimal(amount_a)
        * to_decimal(amount_b)
    )


def divide_amounts(
    amount_a: NumericInput,
    amount_b: NumericInput,
) -> Decimal:

    divisor = to_decimal(amount_b)

    if divisor == 0:
        raise ZeroDivisionError(
            "Cannot divide by zero."
        )

    return (
        to_decimal(amount_a)
        / divisor
    )


# ==========================================================
# AMOUNT COMPARISON
# ==========================================================

def amounts_equal(
    amount_a: NumericInput,
    amount_b: NumericInput,
    precision: int = DEFAULT_PRECISION,
) -> bool:

    first = quantize_amount(
        amount_a,
        precision,
    )

    second = quantize_amount(
        amount_b,
        precision,
    )

    return first == second


def amount_difference(
    amount_a: NumericInput,
    amount_b: NumericInput,
) -> Decimal:

    return abs(
        to_decimal(amount_a)
        - to_decimal(amount_b)
    )


def is_within_tolerance(
    amount_a: NumericInput,
    amount_b: NumericInput,
    tolerance: NumericInput = Decimal("0.00"),
) -> bool:

    difference = amount_difference(
        amount_a,
        amount_b,
    )

    allowed_difference = to_decimal(
        tolerance
    )

    if allowed_difference < 0:
        raise ValueError(
            "Tolerance cannot be negative."
        )

    return difference <= allowed_difference


# ==========================================================
# PERCENTAGE CALCULATIONS
# ==========================================================

def calculate_percentage(
    amount: NumericInput,
    percentage: NumericInput,
    precision: int = DEFAULT_PRECISION,
) -> Decimal:

    result = (
        to_decimal(amount)
        * to_decimal(percentage)
        / Decimal("100")
    )

    return quantize_amount(
        result,
        precision,
    )


def calculate_percentage_difference(
    amount_a: NumericInput,
    amount_b: NumericInput,
) -> Optional[Decimal]:

    first = to_decimal(amount_a)
    second = to_decimal(amount_b)

    if first == 0:
        return None

    difference = abs(first - second)

    return (
        difference / abs(first)
    ) * Decimal("100")


# ==========================================================
# AMOUNT FORMATTING
# ==========================================================

def format_amount(
    value: NumericInput,
    precision: int = DEFAULT_PRECISION,
    thousand_separator: bool = True,
) -> str:

    amount = quantize_amount(
        value,
        precision,
    )

    if thousand_separator:

        return f"{amount:,.{precision}f}"

    return f"{amount:.{precision}f}"


def decimal_to_string(
    value: NumericInput,
) -> str:

    return format(
        to_decimal(value),
        "f",
    )


# ==========================================================
# RECONCILIATION AMOUNT VALIDATION
# ==========================================================

def validate_amount(
    value: NumericInput,
    allow_negative: bool = True,
    allow_zero: bool = True,
) -> Decimal:

    amount = to_decimal(value)

    if not allow_negative and amount < 0:
        raise ValueError(
            "Negative amounts are not permitted."
        )

    if not allow_zero and amount == 0:
        raise ValueError(
            "Zero amounts are not permitted."
        )

    return amount