from typing import Optional

from fastapi import HTTPException, status


class ReportController:
    """
    Handles reporting operations within ReconX.

    Responsibilities include:
    - Generating reconciliation reports.
    - Retrieving reconciliation summaries.
    - Generating exception reports.
    - Retrieving transaction reports.
    - Exporting reconciliation results.
    """

    def __init__(self, reporting_service):
        self.reporting_service = reporting_service

    def generate_reconciliation_report(self, run_id: int):
        """Generate a report for a reconciliation run."""

        try:
            result = self.reporting_service.generate_reconciliation_report(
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
                detail="Unable to generate reconciliation report."
            ) from exc

    def get_reconciliation_summary(self, run_id: int):
        """Retrieve the summary of a reconciliation run."""

        try:
            result = self.reporting_service.get_reconciliation_summary(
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
                detail="Unable to retrieve reconciliation summary."
            ) from exc

    def generate_exception_report(
        self,
        run_id: int,
        exception_type: Optional[str] = None
    ):
        """Generate a report containing reconciliation exceptions."""

        try:
            return self.reporting_service.generate_exception_report(
                run_id=run_id,
                exception_type=exception_type
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to generate exception report."
            ) from exc

    def generate_transaction_report(
        self,
        run_id: int,
        transaction_status: Optional[str] = None
    ):
        """Generate a report of transactions within a reconciliation run."""

        try:
            return self.reporting_service.generate_transaction_report(
                run_id=run_id,
                transaction_status=transaction_status
            )

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to generate transaction report."
            ) from exc

    def export_reconciliation_report(
        self,
        run_id: int,
        file_format: str = "xlsx"
    ):
        """Export a reconciliation report in the requested format."""

        try:
            supported_formats = {"xlsx", "csv", "json"}

            if file_format.lower() not in supported_formats:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        "Unsupported file format. "
                        "Supported formats are XLSX, CSV and JSON."
                    )
                )

            result = self.reporting_service.export_reconciliation_report(
                run_id=run_id,
                file_format=file_format.lower()
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Reconciliation report not found."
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
                detail="Unable to export reconciliation report."
            ) from exc