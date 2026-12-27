from typing import Any, Dict, Optional

from fastapi import HTTPException, status


class ExceptionController:
    """
    Handles application-level exception management.

    Responsibilities include:
    - Retrieving reconciliation exceptions.
    - Viewing individual exceptions.
    - Updating exception status.
    - Resolving exceptions.
    - Reprocessing exceptions.
    - Tracking exception lifecycle.
    """

    def __init__(self, exception_service):
        self.exception_service = exception_service

    def get_exception(self, exception_id: int):
        """Retrieve an individual exception."""

        try:
            result = self.exception_service.get_exception(exception_id)

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Exception not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve exception."
            ) from exc

    def get_all_exceptions(
        self,
        skip: int = 0,
        limit: int = 100,
        reconciliation_id: Optional[int] = None,
        exception_type: Optional[str] = None,
        exception_status: Optional[str] = None
    ):
        """Retrieve exceptions with optional filters."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            return self.exception_service.get_all_exceptions(
                skip=skip,
                limit=limit,
                reconciliation_id=reconciliation_id,
                exception_type=exception_type,
                exception_status=exception_status
            )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve exceptions."
            ) from exc

    def update_exception_status(
        self,
        exception_id: int,
        data: Dict[str, Any]
    ):
        """Update the status of an exception."""

        try:
            result = self.exception_service.update_exception_status(
                exception_id,
                data
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Exception not found."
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
                detail="Unable to update exception status."
            ) from exc

    def resolve_exception(
        self,
        exception_id: int,
        resolution_data: Dict[str, Any]
    ):
        """Resolve an identified reconciliation exception."""

        try:
            result = self.exception_service.resolve_exception(
                exception_id,
                resolution_data
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Exception not found."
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
                detail="Unable to resolve exception."
            ) from exc

    def reprocess_exception(self, exception_id: int):
        """Request reprocessing of an existing exception."""

        try:
            result = self.exception_service.reprocess_exception(
                exception_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Exception not found."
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
                detail="Unable to reprocess exception."
            ) from exc

    def get_exception_history(self, exception_id: int):
        """Retrieve the audit and lifecycle history of an exception."""

        try:
            result = self.exception_service.get_exception_history(
                exception_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Exception not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve exception history."
            ) from exc