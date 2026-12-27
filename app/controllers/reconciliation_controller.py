from typing import Any, Dict, Optional

from fastapi import HTTPException, status


class ReconciliationController:
    """
    Handles application-level reconciliation operations.

    Responsibilities include:
    - Creating reconciliation configurations.
    - Retrieving reconciliation records.
    - Initiating reconciliation runs.
    - Monitoring reconciliation runs.
    - Retrieving reconciliation results.
    - Cancelling eligible reconciliation runs.
    """

    def __init__(self, reconciliation_service):
        self.reconciliation_service = reconciliation_service

    def create_reconciliation(self, data: Dict[str, Any]):
        """Create a new reconciliation configuration."""

        try:
            return self.reconciliation_service.create_reconciliation(
                data
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to create reconciliation."
            ) from exc

    def get_reconciliation(self, reconciliation_id: int):
        """Retrieve a reconciliation configuration."""

        try:
            result = self.reconciliation_service.get_reconciliation(
                reconciliation_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reconciliation not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve reconciliation."
            ) from exc

    def get_all_reconciliations(
        self,
        skip: int = 0,
        limit: int = 100
    ):
        """Retrieve reconciliation configurations."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            return self.reconciliation_service.get_all_reconciliations(
                skip=skip,
                limit=limit
            )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve reconciliations."
            ) from exc

    def update_reconciliation(
        self,
        reconciliation_id: int,
        data: Dict[str, Any]
    ):
        """Update a reconciliation configuration."""

        try:
            result = self.reconciliation_service.update_reconciliation(
                reconciliation_id,
                data
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reconciliation not found."
                )

            return result

        except HTTPException:
            raise

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to update reconciliation."
            ) from exc

    def run_reconciliation(
        self,
        reconciliation_id: int,
        run_parameters: Optional[Dict[str, Any]] = None
    ):
        """Initiate a reconciliation run."""

        try:
            result = self.reconciliation_service.run_reconciliation(
                reconciliation_id,
                run_parameters or {}
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reconciliation not found."
                )

            return result

        except HTTPException:
            raise

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to initiate reconciliation."
            ) from exc

    def get_reconciliation_run(self, run_id: int):
        """Retrieve the status and details of a reconciliation run."""

        try:
            result = self.reconciliation_service.get_reconciliation_run(
                run_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reconciliation run not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve reconciliation run."
            ) from exc

    def get_reconciliation_results(
        self,
        run_id: int,
        skip: int = 0,
        limit: int = 100
    ):
        """Retrieve results from a completed or ongoing reconciliation run."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            result = self.reconciliation_service.get_reconciliation_results(
                run_id,
                skip=skip,
                limit=limit
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reconciliation run not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve reconciliation results."
            ) from exc

    def cancel_reconciliation_run(self, run_id: int):
        """Request cancellation of an eligible reconciliation run."""

        try:
            result = self.reconciliation_service.cancel_reconciliation_run(
                run_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reconciliation run not found."
                )

            return result

        except HTTPException:
            raise

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to cancel reconciliation run."
            ) from exc