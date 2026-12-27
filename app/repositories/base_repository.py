from typing import (
    Any,
    Dict,
    Generic,
    List,
    Optional,
    Type,
    TypeVar,
)

from sqlalchemy import select, func, delete
from sqlalchemy.orm import Session

from app.models.base import Base


ModelType = TypeVar("ModelType", bound=Base)


class RepositoryError(Exception):
    """Base exception for repository operations."""


class RecordNotFoundError(RepositoryError):
    """Raised when a requested database record does not exist."""


class RepositoryValidationError(RepositoryError):
    """Raised when repository input is invalid."""


class BaseRepository(Generic[ModelType]):
    """
    Generic repository providing reusable database operations.

    All specialised repositories inherit from this class.

    Database commits are controlled by the service layer.
    Repository operations use flush() where necessary.
    """

    def __init__(
        self,
        session: Session,
        model: Type[ModelType],
    ):
        if session is None:
            raise RepositoryValidationError(
                "A valid database session is required."
            )

        self.session = session
        self.model = model

    # ---------------------------------------------------------
    # CREATE
    # ---------------------------------------------------------

    def create(
        self,
        data: Dict[str, Any],
        flush: bool = True,
    ) -> ModelType:
        """
        Creates a single database record.
        """

        if not isinstance(data, dict):
            raise RepositoryValidationError(
                "Create data must be a dictionary."
            )

        try:
            record = self.model(**data)

            self.session.add(record)

            if flush:
                self.session.flush()

            return record

        except Exception as exc:
            raise RepositoryError(
                f"Failed to create {self.model.__name__}: {exc}"
            ) from exc

    def bulk_create(
        self,
        records: List[Dict[str, Any]],
        flush: bool = True,
    ) -> List[ModelType]:
        """
        Creates multiple database records.

        Uses ORM instances and add_all() so generated IDs and ORM
        relationships remain available.
        """

        if not records:
            return []

        try:
            objects = [
                self.model(**record)
                for record in records
            ]

            self.session.add_all(objects)

            if flush:
                self.session.flush()

            return objects

        except Exception as exc:
            raise RepositoryError(
                f"Bulk creation failed for {self.model.__name__}: {exc}"
            ) from exc

    # ---------------------------------------------------------
    # READ
    # ---------------------------------------------------------

    def get_by_id(
        self,
        record_id: str,
    ) -> Optional[ModelType]:

        if not record_id:
            return None

        statement = select(self.model).where(
            self.model.id == record_id
        )

        return self.session.execute(
            statement
        ).scalar_one_or_none()

    def get_by_id_or_raise(
        self,
        record_id: str,
    ) -> ModelType:

        record = self.get_by_id(record_id)

        if record is None:
            raise RecordNotFoundError(
                f"{self.model.__name__} with ID "
                f"{record_id} was not found."
            )

        return record

    def get_first(
        self,
        **filters,
    ) -> Optional[ModelType]:

        statement = select(self.model)

        for field, value in filters.items():

            if not hasattr(self.model, field):
                raise RepositoryValidationError(
                    f"Unknown model field: {field}"
                )

            statement = statement.where(
                getattr(self.model, field) == value
            )

        return self.session.execute(
            statement.limit(1)
        ).scalar_one_or_none()

    def get_all(
        self,
        limit: Optional[int] = None,
        offset: int = 0,
        order_by: Optional[str] = None,
        descending: bool = False,
    ) -> List[ModelType]:

        statement = select(self.model)

        if order_by:

            if not hasattr(self.model, order_by):
                raise RepositoryValidationError(
                    f"Unknown order field: {order_by}"
                )

            column = getattr(self.model, order_by)

            statement = statement.order_by(
                column.desc() if descending else column.asc()
            )

        if offset < 0:
            raise RepositoryValidationError(
                "Offset cannot be negative."
            )

        if limit is not None:

            if limit <= 0:
                raise RepositoryValidationError(
                    "Limit must be positive."
                )

            statement = statement.limit(limit)

        if offset:
            statement = statement.offset(offset)

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    def filter_by(
        self,
        filters: Dict[str, Any],
        limit: Optional[int] = None,
        offset: int = 0,
    ) -> List[ModelType]:

        statement = select(self.model)

        for field, value in filters.items():

            if not hasattr(self.model, field):
                raise RepositoryValidationError(
                    f"Unknown model field: {field}"
                )

            statement = statement.where(
                getattr(self.model, field) == value
            )

        if limit is not None:
            statement = statement.limit(limit)

        if offset:
            statement = statement.offset(offset)

        return list(
            self.session.execute(
                statement
            ).scalars().all()
        )

    # ---------------------------------------------------------
    # UPDATE
    # ---------------------------------------------------------

    def update(
        self,
        record_id: str,
        data: Dict[str, Any],
        flush: bool = True,
    ) -> ModelType:

        record = self.get_by_id_or_raise(record_id)

        if not isinstance(data, dict):
            raise RepositoryValidationError(
                "Update data must be a dictionary."
            )

        try:
            for field, value in data.items():

                if field == "id":
                    continue

                if not hasattr(record, field):
                    raise RepositoryValidationError(
                        f"Unknown model field: {field}"
                    )

                setattr(record, field, value)

            if flush:
                self.session.flush()

            return record

        except Exception as exc:
            raise RepositoryError(
                f"Failed to update {self.model.__name__}: {exc}"
            ) from exc

    # ---------------------------------------------------------
    # DELETE
    # ---------------------------------------------------------

    def delete(
        self,
        record_id: str,
        flush: bool = True,
    ) -> bool:

        record = self.get_by_id(record_id)

        if record is None:
            return False

        try:
            self.session.delete(record)

            if flush:
                self.session.flush()

            return True

        except Exception as exc:
            raise RepositoryError(
                f"Failed to delete {self.model.__name__}: {exc}"
            ) from exc

    def delete_by_filter(
        self,
        filters: Dict[str, Any],
        flush: bool = True,
    ) -> int:

        conditions = []

        for field, value in filters.items():

            if not hasattr(self.model, field):
                raise RepositoryValidationError(
                    f"Unknown model field: {field}"
                )

            conditions.append(
                getattr(self.model, field) == value
            )

        statement = delete(self.model).where(*conditions)

        try:
            result = self.session.execute(statement)

            if flush:
                self.session.flush()

            return result.rowcount or 0

        except Exception as exc:
            raise RepositoryError(
                f"Filtered deletion failed: {exc}"
            ) from exc

    # ---------------------------------------------------------
    # COUNT AND EXISTENCE
    # ---------------------------------------------------------

    def count(
        self,
        **filters,
    ) -> int:

        statement = select(
            func.count()
        ).select_from(self.model)

        for field, value in filters.items():

            if not hasattr(self.model, field):
                raise RepositoryValidationError(
                    f"Unknown model field: {field}"
                )

            statement = statement.where(
                getattr(self.model, field) == value
            )

        return self.session.execute(
            statement
        ).scalar_one()

    def exists(
        self,
        **filters,
    ) -> bool:

        return self.count(**filters) > 0

    # ---------------------------------------------------------
    # REFRESH
    # ---------------------------------------------------------

    def refresh(
        self,
        record: ModelType,
    ) -> ModelType:

        self.session.refresh(record)

        return record

    # ---------------------------------------------------------
    # FLUSH
    # ---------------------------------------------------------

    def flush(self):
        self.session.flush()