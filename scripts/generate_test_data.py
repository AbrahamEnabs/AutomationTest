import argparse
import csv
import random

from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path


# ==========================================================
# CONFIGURATION
# ==========================================================

BASE_DIR = Path(__file__).resolve().parents[1]

OUTPUT_DIR = BASE_DIR / "test_data"

SOURCE_A_FILE = OUTPUT_DIR / "source_a_transactions.csv"
SOURCE_B_FILE = OUTPUT_DIR / "source_b_transactions.csv"

DEFAULT_RECORDS = 1000

CURRENCIES = [
    "NGN",
    "USD",
    "GBP",
    "EUR",
]


# ==========================================================
# TRANSACTION GENERATOR
# ==========================================================

def generate_transaction(
    reference: str,
    transaction_date: date,
    amount: Decimal,
    currency: str,
    source: str,
) -> dict:

    return {
        "transaction_reference": reference,
        "amount": f"{amount:.2f}",
        "currency": currency,
        "transaction_date": transaction_date.isoformat(),
        "description": f"Test transaction {reference}",
        "transaction_type": "CREDIT",
        "status": "SUCCESS",
        "source": source,
    }


# ==========================================================
# CSV WRITER
# ==========================================================

def write_csv(
    file_path: Path,
    transactions: list,
) -> None:

    if not transactions:
        raise ValueError(
            f"No transactions supplied for {file_path.name}"
        )

    fieldnames = list(transactions[0].keys())

    with file_path.open(
        "w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
        )

        writer.writeheader()
        writer.writerows(transactions)

    print(
        f"Generated {len(transactions):,} records: "
        f"{file_path}"
    )


# ==========================================================
# TEST DATA GENERATION
# ==========================================================

def generate_test_data(
    records: int = DEFAULT_RECORDS,
    seed: int = 42,
) -> dict:

    if records < 10:
        raise ValueError(
            "Generate at least 10 transactions."
        )

    random.seed(seed)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    source_a = []
    source_b = []

    start_date = date(2026, 1, 1)

    # ------------------------------------------------------
    # GENERATE COMMON TRANSACTIONS
    # ------------------------------------------------------

    for index in range(records):

        reference = f"TXN-{index + 1:010d}"

        transaction_date = (
            start_date
            + timedelta(days=random.randint(0, 90))
        )

        amount = Decimal(
            str(random.randint(1000, 500000))
        ).quantize(Decimal("0.01"))

        currency = random.choice(CURRENCIES)

        transaction_a = generate_transaction(
            reference,
            transaction_date,
            amount,
            currency,
            "SOURCE_A",
        )

        transaction_b = generate_transaction(
            reference,
            transaction_date,
            amount,
            currency,
            "SOURCE_B",
        )

        source_a.append(transaction_a)
        source_b.append(transaction_b)

    # ------------------------------------------------------
    # AMOUNT MISMATCHES
    # ------------------------------------------------------

    mismatch_count = max(1, records // 50)

    for transaction in random.sample(
        source_b,
        mismatch_count,
    ):

        original_amount = Decimal(
            transaction["amount"]
        )

        transaction["amount"] = str(
            original_amount + Decimal("150.00")
        )

    # ------------------------------------------------------
    # MISSING TRANSACTIONS IN SOURCE B
    # ------------------------------------------------------

    missing_b_count = max(1, records // 40)

    missing_from_b = random.sample(
        source_a,
        missing_b_count,
    )

    missing_references = {
        transaction["transaction_reference"]
        for transaction in missing_from_b
    }

    source_b = [
        transaction
        for transaction in source_b
        if transaction["transaction_reference"]
        not in missing_references
    ]

    # ------------------------------------------------------
    # MISSING TRANSACTIONS IN SOURCE A
    # ------------------------------------------------------

    missing_a_count = max(1, records // 40)

    for index in range(missing_a_count):

        reference = f"EXTRA-B-{index + 1:08d}"

        transaction_date = (
            start_date
            + timedelta(days=random.randint(0, 90))
        )

        amount = Decimal(
            str(random.randint(1000, 500000))
        ).quantize(Decimal("0.01"))

        source_b.append(
            generate_transaction(
                reference,
                transaction_date,
                amount,
                random.choice(CURRENCIES),
                "SOURCE_B",
            )
        )

    # ------------------------------------------------------
    # DUPLICATE TRANSACTIONS
    # ------------------------------------------------------

    duplicate_count = max(1, records // 100)

    duplicate_candidates = random.sample(
        source_a,
        duplicate_count,
    )

    for transaction in duplicate_candidates:

        duplicate = transaction.copy()

        source_a.append(duplicate)

    # ------------------------------------------------------
    # RANDOMIZE SOURCE ORDER
    # ------------------------------------------------------

    random.shuffle(source_a)
    random.shuffle(source_b)

    # ------------------------------------------------------
    # WRITE FILES
    # ------------------------------------------------------

    write_csv(
        SOURCE_A_FILE,
        source_a,
    )

    write_csv(
        SOURCE_B_FILE,
        source_b,
    )

    # ------------------------------------------------------
    # SUMMARY
    # ------------------------------------------------------

    summary = {
        "source_a_records": len(source_a),
        "source_b_records": len(source_b),
        "original_common_records": records,
        "amount_mismatches": mismatch_count,
        "missing_from_source_b": missing_b_count,
        "missing_from_source_a": missing_a_count,
        "duplicates_in_source_a": duplicate_count,
        "source_a_file": str(SOURCE_A_FILE),
        "source_b_file": str(SOURCE_B_FILE),
    }

    print("\nTEST DATA GENERATION COMPLETED")
    print("=" * 50)

    for key, value in summary.items():
        print(f"{key}: {value}")

    return summary


# ==========================================================
# COMMAND LINE INTERFACE
# ==========================================================

def main():

    parser = argparse.ArgumentParser(
        description="ReconX Test Data Generator"
    )

    parser.add_argument(
        "--records",
        type=int,
        default=DEFAULT_RECORDS,
        help="Number of original common transactions.",
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducible datasets.",
    )

    args = parser.parse_args()

    generate_test_data(
        records=args.records,
        seed=args.seed,
    )


if __name__ == "__main__":
    main()