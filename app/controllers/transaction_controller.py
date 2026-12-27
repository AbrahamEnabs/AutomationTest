from typing import Optional

from fastapi import HTTPException, status


class TransactionController:
    """
    Handles transaction-related application operations.

    Responsibilities include:
    - Retrieving individual transactions.
    - Retrieving transactions by reconciliation run.
    - Filtering transactions by source and status.
    - Searching for transactions.
    - Retrieving transaction matching information.
    """

    def __init__(self, transaction_service):
        self.transaction_service = transaction_service

    def get_transaction(self, transaction_id: int):
        """Retrieve an individual transaction."""

        try:
            result = self.transaction_service.get_transaction(
                transaction_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Transaction not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve transaction."
            ) from exc

    def get_all_transactions(
        self,
        skip: int = 0,
        limit: int = 100,
        reconciliation_run_id: Optional[int] = None,
        data_source_id: Optional[int] = None,
        transaction_status: Optional[str] = None
    ):
        """Retrieve transactions with optional filters."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            return self.transaction_service.get_all_transactions(
                skip=skip,
                limit=limit,
                reconciliation_run_id=reconciliation_run_id,
                data_source_id=data_source_id,
                transaction_status=transaction_status
            )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve transactions."
            ) from exc

    def get_transactions_by_run(
        self,
        run_id: int,
        skip: int = 0,
        limit: int = 100
    ):
        """Retrieve transactions associated with a reconciliation run."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            return self.transaction_service.get_transactions_by_run(
                run_id=run_id,
                skip=skip,
                limit=limit
            )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve transactions for this run."
            ) from exc

    def get_transactions_by_source(
        self,
        data_source_id: int,
        skip: int = 0,
        limit: int = 100
    ):
        """Retrieve transactions originating from a particular data source."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            return self.transaction_service.get_transactions_by_source(
                data_source_id=data_source_id,
                skip=skip,
                limit=limit
            )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve source transactions."
            ) from exc

    def search_transactions(
        self,
        reference: Optional[str] = None,
        amount: Optional[float] = None,
        currency: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ):
        """Search transactions using selected transaction attributes."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            if not any(
                value is not None
                for value in (reference, amount, currency)
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Provide at least one search parameter."
                )

            return self.transaction_service.search_transactions(
                reference=reference,
                amount=amount,
                currency=currency,
                skip=skip,
                limit=limit
            )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to search transactions."
            ) from exc

    def get_transaction_matches(self, transaction_id: int):
        """Retrieve matching information for a transaction."""

        try:
            result = self.transaction_service.get_transaction_matches(
                transaction_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Transaction or matching information not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve transaction matches."
            ) from exc