from typing import Optional

from sqlalchemy.orm import Session

from app.repositories.transaction_repository import (
    TransactionRepository
)


class TransactionServiceError(Exception):
    """Base exception for transaction service errors."""


class TransactionNotFoundError(TransactionServiceError):
    """Raised when a transaction cannot be found."""


class TransactionService:

    def __init__(self, db: Session):

        self.db = db

        self.repository = TransactionRepository(db)

    def get_transaction(
        self,
        transaction_id: str
    ):

        transaction = self.repository.get_by_id(
            transaction_id
        )

        if not transaction:
            raise TransactionNotFoundError(
                "Transaction not found."
            )

        return transaction

    def get_transactions(
        self,
        skip: int = 0,
        limit: int = 100,
        reconciliation_id: Optional[str] = None,
        run_id: Optional[str] = None,
        data_source_id: Optional[str] = None,
        matching_status: Optional[str] = None
    ):

        filters = {}

        if reconciliation_id:
            filters["reconciliation_id"] = reconciliation_id

        if run_id:
            filters["reconciliation_run_id"] = run_id

        if data_source_id:
            filters["data_source_id"] = data_source_id

        if matching_status:
            filters["matching_status"] = matching_status.upper()

        return self.repository.filter_by(
            skip=skip,
            limit=limit,
            **filters
        )

    def get_transactions_by_reference(
        self,
        reference: str
    ):

        return self.repository.get_by_reference(
            reference
        )

    def get_transactions_by_source(
        self,
        data_source_id: str,
        skip: int = 0,
        limit: int = 100
    ):

        return self.repository.get_by_data_source(
            data_source_id,
            skip=skip,
            limit=limit
        )

    def get_unmatched_transactions(
        self,
        reconciliation_id: str,
        skip: int = 0,
        limit: int = 100
    ):

        return self.repository.get_unmatched(
            reconciliation_id=reconciliation_id,
            skip=skip,
            limit=limit
        )

    def get_matched_transactions(
        self,
        reconciliation_id: str,
        skip: int = 0,
        limit: int = 100
    ):

        return self.repository.get_by_matching_status(
            reconciliation_id=reconciliation_id,
            matching_status="MATCHED",
            skip=skip,
            limit=limit
        )

    def get_transaction_matches(
        self,
        transaction_id: str
    ):

        transaction = self.get_transaction(
            transaction_id
        )

        if not transaction.matched_transaction_id:
            return {
                "transaction_id": transaction_id,
                "matched": False,
                "matches": []
            }

        matched_transaction = self.repository.get_by_id(
            transaction.matched_transaction_id
        )

        return {
            "transaction_id": transaction_id,
            "matched": matched_transaction is not None,
            "matches": (
                [matched_transaction]
                if matched_transaction
                else []
            )
        }

    def get_transaction_statistics(
        self,
        reconciliation_id: Optional[str] = None,
        run_id: Optional[str] = None
    ):

        return self.repository.get_transaction_counts(
            reconciliation_id=reconciliation_id,
            run_id=run_id
        )

    def get_total_transaction_amount(
        self,
        reconciliation_id: Optional[str] = None,
        run_id: Optional[str] = None
    ):

        return self.repository.get_total_amount(
            reconciliation_id=reconciliation_id,
            run_id=run_id
        )