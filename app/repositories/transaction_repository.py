from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import select, and_, or_, desc, func

from app.models.transaction import Transaction

from app.repositories.base_repository import (
    BaseRepository,
    RepositoryValidationError,
)


class TransactionRepository(BaseRepository[Transaction]):
    """
    Repository for transaction records.

    Provides efficient database access for reconciliation operations.
    """

    def __init__(self, session):
        super().__init__(
            session=session,
            model=Transaction,
        )

    # ---------------------------------------------------------
    # CREATE TRANSACTION
    # ---------------------------------------------------------

    def create_transaction(
        self,
        reconciliation_id: str,
        reconciliation_run_id: str,
        data_source_id: str,
        transaction_data: Dict[str, Any],
        extraction_batch_id: Optional[str] = None,
        flush: bool = True,
    ) -> Transaction:

        if not reconciliation_id:
            raise RepositoryValidationError(
                "Reconciliation ID is required."
            )

        if not reconciliation_run_id:
            raise RepositoryValidationError(
                "Reconciliation run ID is required."
            )

        if not data_source_id:
            raise RepositoryValidationError(
                "Data source ID is required."
            )

        if not isinstance(transaction_data, dict):
            raise RepositoryValidationError(
                "Transaction data must be a dictionary."
            )

        allowed_fields = {
            "external_transaction_id",
            "transaction_reference",
            "transaction_type",
            "amount",
            "currency",
            "transaction_fee",
            "net_amount",
            "transaction_date",
            "transaction_timestamp",
            "settlement_date",
            "value_date",
            "account_number",
            "source_account",
            "destination_account",
            "counterparty_name",
            "counterparty_reference",
            "description",
            "narration",
            "record_status",
            "validation_status",
            "validation_errors",
            "is_duplicate",
            "duplicate_group_id",
            "matching_status",
            "matched_transaction_id",
            "source_record_number",
            "source_file_name",
            "source_batch_number",
            "record_fingerprint",
            "raw_data",
            "additional_data",
            "extracted_at",
            "standardised_at",
            "processed_at",
        }

        invalid_fields = set(transaction_data) - allowed_fields

        if invalid_fields:
            raise RepositoryValidationError(
                f"Unsupported transaction fields: {invalid_fields}"
            )

        payload = {
            "reconciliation_id": reconciliation_id,
            "reconciliation_run_id": reconciliation_run_id,
            "data_source_id": data_source_id,
            "extraction_batch_id": extraction_batch_id,
            **transaction_data,
        }

        return self.create(
            payload,
            flush=flush,
        )

    # ---------------------------------------------------------
    # BULK TRANSACTION INSERTION
    # ---------------------------------------------------------

    def bulk_create_transactions(
        self,
        reconciliation_id: str,
        reconciliation_run_id: str,
        data_source_id: str,
        transactions: List[Dict[str, Any]],
        extraction_batch_id: Optional[str] = None,
        flush: bool = True,
    ) -> List[Transaction]:

        if not transactions:
            return []

        allowed_fields = {
            "external_transaction_id",
            "transaction_reference",
            "transaction_type",
            "amount",
            "currency",
            "transaction_fee",
            "net_amount",
            "transaction_date",
            "transaction_timestamp",
            "settlement_date",
            "value_date",
            "account_number",
            "source_account",
            "destination_account",
            "counterparty_name",
            "counterparty_reference",
            "description",
            "narration",
            "record_status",
            "validation_status",
            "validation_errors",
            "is_duplicate",
            "duplicate_group_id",
            "matching_status",
            "matched_transaction_id",
            "source_record_number",
            "source_file_name",
            "source_batch_number",
            "record_fingerprint",
            "raw_data",
            "additional_data",
            "extracted_at",
            "standardised_at",
            "processed_at",
        }

        payloads = []

        for transaction in transactions:

            if not isinstance(transaction, dict):
                raise RepositoryValidationError(
                    "Each transaction must be a dictionary."
                )

            invalid_fields = set(transaction) - allowed_fields

            if invalid_fields:
                raise RepositoryValidationError(
                    f"Unsupported transaction fields: {invalid_fields}"
                )

            payloads.append({
                "reconciliation_id": reconciliation_id,
                "reconciliation_run_id": reconciliation_run_id,
                "data_source_id": data_source_id,
                "extraction_batch_id": extraction_batch_id,
                **transaction,
            })

        return self.bulk_create(
            payloads,
            flush=flush,
        )

    # ---------------------------------------------------------
    # LOOKUP BY REFERENCE
    # ---------------------------------------------------------

    def get_by_reference(
        self,
        transaction_reference: str,
        reconciliation_run_id: Optional[str] = None,
        data_source_id: Optional[str] = None,
    ) -> List[Transaction]:

        statement = select(Transaction).where(
            Transaction.transaction_reference
            == transaction_reference
        )

        if reconciliation_run_id:
            statement = statement.where(
                Transaction.reconciliation_run_id
                == reconciliation_run_id
            )

        if data_source_id:
            statement = statement.where(
                Transaction.data_source_id
                == data_source_id
            )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # LOOKUP BY SOURCE
    # ---------------------------------------------------------

    def get_by_data_source(
        self,
        reconciliation_run_id: str,
        data_source_id: str,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[Transaction]:

        statement = (
            select(Transaction)
            .where(
                and_(
                    Transaction.reconciliation_run_id
                    == reconciliation_run_id,
                    Transaction.data_source_id
                    == data_source_id,
                )
            )
            .order_by(Transaction.id.asc())
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # LOOKUP BY RECONCILIATION RUN
    # ---------------------------------------------------------

    def get_by_run(
        self,
        reconciliation_run_id: str,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[Transaction]:

        statement = (
            select(Transaction)
            .where(
                Transaction.reconciliation_run_id
                == reconciliation_run_id
            )
            .order_by(Transaction.id.asc())
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # MATCHING STATUS
    # ---------------------------------------------------------

    def get_by_matching_status(
        self,
        reconciliation_run_id: str,
        matching_status: str,
        data_source_id: Optional[str] = None,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[Transaction]:

        statement = select(Transaction).where(
            and_(
                Transaction.reconciliation_run_id
                == reconciliation_run_id,
                Transaction.matching_status
                == matching_status.upper(),
            )
        )

        if data_source_id:
            statement = statement.where(
                Transaction.data_source_id == data_source_id
            )

        statement = (
            statement
            .order_by(Transaction.id.asc())
            .limit(limit)
            .offset(offset)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def get_unmatched(
        self,
        reconciliation_run_id: str,
        data_source_id: Optional[str] = None,
        limit: int = 1000,
        offset: int = 0,
    ) -> List[Transaction]:

        return self.get_by_matching_status(
            reconciliation_run_id=reconciliation_run_id,
            matching_status="UNMATCHED",
            data_source_id=data_source_id,
            limit=limit,
            offset=offset,
        )

    # ---------------------------------------------------------
    # CANDIDATE RETRIEVAL
    # ---------------------------------------------------------

    def find_candidates(
        self,
        reconciliation_run_id: str,
        data_source_id: str,
        transaction_reference: Optional[str] = None,
        amount: Optional[Decimal] = None,
        currency: Optional[str] = None,
        transaction_date: Optional[date] = None,
        amount_tolerance: Decimal = Decimal("0.00"),
        date_tolerance_days: int = 0,
        limit: int = 100,
    ) -> List[Transaction]:
        """
        Retrieves candidate transactions from a data source.

        This method supports database-backed candidate matching.

        It deliberately does not filter by extraction batch number.
        """

        if amount_tolerance < 0:
            raise RepositoryValidationError(
                "Amount tolerance cannot be negative."
            )

        if date_tolerance_days < 0:
            raise RepositoryValidationError(
                "Date tolerance cannot be negative."
            )

        if limit <= 0:
            raise RepositoryValidationError(
                "Candidate limit must be positive."
            )

        conditions = [
            Transaction.reconciliation_run_id
            == reconciliation_run_id,

            Transaction.data_source_id
            == data_source_id,

            Transaction.matching_status == "UNMATCHED",

            Transaction.record_status == "VALID",
        ]

        candidate_conditions = []

        if transaction_reference:
            candidate_conditions.append(
                Transaction.transaction_reference
                == transaction_reference
            )

        if amount is not None:
            candidate_conditions.append(
                Transaction.amount.between(
                    amount - amount_tolerance,
                    amount + amount_tolerance,
                )
            )

        if currency:
            candidate_conditions.append(
                Transaction.currency == currency
            )

        if transaction_date is not None:

            from datetime import timedelta

            start_date = transaction_date - timedelta(
                days=date_tolerance_days
            )

            end_date = transaction_date + timedelta(
                days=date_tolerance_days
            )

            candidate_conditions.append(
                Transaction.transaction_date.between(
                    start_date,
                    end_date,
                )
            )

        if not candidate_conditions:
            raise RepositoryValidationError(
                "At least one candidate search criterion is required."
            )

        statement = (
            select(Transaction)
            .where(
                *conditions,
                or_(*candidate_conditions),
            )
            .order_by(Transaction.id.asc())
            .limit(limit)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # UPDATE MATCHING STATUS
    # ---------------------------------------------------------

    def update_matching_status(
        self,
        transaction_id: str,
        matching_status: str,
        matched_transaction_id: Optional[str] = None,
        flush: bool = True,
    ) -> Transaction:

        transaction = self.get_by_id_or_raise(
            transaction_id
        )

        status = matching_status.upper()

        allowed_statuses = {
            "UNMATCHED",
            "MATCHED",
            "PENDING",
            "DUPLICATE",
            "POTENTIAL_MATCH",
            "EXCEPTION",
        }

        if status not in allowed_statuses:
            raise RepositoryValidationError(
                f"Unsupported matching status: {status}"
            )

        transaction.matching_status = status

        transaction.matched_transaction_id = (
            matched_transaction_id
        )

        if status in ("MATCHED", "EXCEPTION"):
            transaction.processed_at = datetime.now().astimezone()

        if flush:
            self.session.flush()

        return transaction

    # ---------------------------------------------------------
    # VALIDATION STATUS
    # ---------------------------------------------------------

    def get_invalid_transactions(
        self,
        reconciliation_run_id: str,
        data_source_id: Optional[str] = None,
        limit: int = 1000,
    ) -> List[Transaction]:

        statement = select(Transaction).where(
            and_(
                Transaction.reconciliation_run_id
                == reconciliation_run_id,
                Transaction.record_status == "INVALID",
            )
        )

        if data_source_id:
            statement = statement.where(
                Transaction.data_source_id == data_source_id
            )

        statement = (
            statement
            .order_by(Transaction.id.asc())
            .limit(limit)
        )

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # TRANSACTION COUNTS
    # ---------------------------------------------------------

    def get_transaction_counts(
        self,
        reconciliation_run_id: str,
        data_source_id: Optional[str] = None,
    ) -> Dict[str, int]:

        base_conditions = [
            Transaction.reconciliation_run_id
            == reconciliation_run_id
        ]

        if data_source_id:
            base_conditions.append(
                Transaction.data_source_id == data_source_id
            )

        def count_status(column, value):

            statement = (
                select(func.count())
                .select_from(Transaction)
                .where(
                    *base_conditions,
                    column == value,
                )
            )

            return self.session.execute(
                statement
            ).scalar_one()

        total = self.session.execute(
            select(func.count())
            .select_from(Transaction)
            .where(*base_conditions)
        ).scalar_one()

        return {
            "total": total,
            "valid": count_status(
                Transaction.record_status,
                "VALID",
            ),
            "invalid": count_status(
                Transaction.record_status,
                "INVALID",
            ),
            "matched": count_status(
                Transaction.matching_status,
                "MATCHED",
            ),
            "unmatched": count_status(
                Transaction.matching_status,
                "UNMATCHED",
            ),
            "pending": count_status(
                Transaction.matching_status,
                "PENDING",
            ),
            "duplicate": count_status(
                Transaction.matching_status,
                "DUPLICATE",
            ),
        }

    # ---------------------------------------------------------
    # FINANCIAL TOTALS
    # ---------------------------------------------------------

    def get_total_amount(
        self,
        reconciliation_run_id: str,
        data_source_id: Optional[str] = None,
    ) -> Decimal:

        conditions = [
            Transaction.reconciliation_run_id
            == reconciliation_run_id,

            Transaction.record_status == "VALID",
        ]

        if data_source_id:
            conditions.append(
                Transaction.data_source_id == data_source_id
            )

        statement = select(
            func.coalesce(
                func.sum(Transaction.amount),
                0,
            )
        ).where(*conditions)

        result = self.session.execute(
            statement
        ).scalar_one()

        return Decimal(str(result))