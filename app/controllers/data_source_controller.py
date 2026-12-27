from typing import Any, Dict, Optional

from fastapi import HTTPException, status


class DataSourceController:
    """
    Handles application-level operations involving data sources.

    Data sources may include:
    - PostgreSQL databases
    - MySQL databases
    - Oracle databases
    - SQL Server databases
    - Excel files
    - CSV files
    """

    def __init__(self, data_source_service):
        self.data_source_service = data_source_service

    def create_data_source(self, data: Dict[str, Any]):
        """Register a new data source."""

        try:
            return self.data_source_service.create_data_source(data)

        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc)
            )

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to create data source."
            ) from exc

    def get_data_source(self, data_source_id: int):
        """Retrieve a data source by its ID."""

        try:
            result = self.data_source_service.get_data_source(data_source_id)

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Data source not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve data source."
            ) from exc

    def get_all_data_sources(
        self,
        skip: int = 0,
        limit: int = 100
    ):
        """Retrieve registered data sources with pagination."""

        try:
            if skip < 0 or limit < 1 or limit > 1000:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid pagination parameters."
                )

            return self.data_source_service.get_all_data_sources(
                skip=skip,
                limit=limit
            )

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to retrieve data sources."
            ) from exc

    def update_data_source(
        self,
        data_source_id: int,
        data: Dict[str, Any]
    ):
        """Update an existing data source."""

        try:
            result = self.data_source_service.update_data_source(
                data_source_id,
                data
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Data source not found."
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
                detail="Unable to update data source."
            ) from exc

    def delete_data_source(self, data_source_id: int):
        """Delete a registered data source."""

        try:
            result = self.data_source_service.delete_data_source(
                data_source_id
            )

            if not result:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Data source not found."
                )

            return {
                "message": "Data source deleted successfully."
            }

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to delete data source."
            ) from exc

    def test_data_source_connection(self, data_source_id: int):
        """Test whether a registered data source is reachable."""

        try:
            result = self.data_source_service.test_connection(
                data_source_id
            )

            if result is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Data source not found."
                )

            return result

        except HTTPException:
            raise

        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Unable to test data source connection."
            ) from exc