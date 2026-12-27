from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.controllers import exception_controller


router = APIRouter(
    prefix="/exceptions",
    tags=["Exceptions"]
)


@router.get("/")
def get_exceptions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    exception_status: Optional[str] = None,
    severity: Optional[str] = None,
    exception_code: Optional[str] = None,
    reconciliation_id: Optional[str] = None,
    db: Session = Depends(get_session)
):
    return exception_controller.get_exceptions(
        db=db,
        skip=skip,
        limit=limit,
        exception_status=exception_status,
        severity=severity,
        exception_code=exception_code,
        reconciliation_id=reconciliation_id
    )


@router.get("/{exception_id}")
def get_exception(
    exception_id: str,
    db: Session = Depends(get_session)
):
    result = exception_controller.get_exception(
        db=db,
        exception_id=exception_id
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception not found."
        )

    return result


@router.get("/{exception_id}/history")
def get_exception_history(
    exception_id: str,
    db: Session = Depends(get_session)
):
    return exception_controller.get_exception_history(
        db=db,
        exception_id=exception_id
    )


@router.patch("/{exception_id}/status")
def update_exception_status(
    exception_id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    result = exception_controller.update_exception_status(
        db=db,
        exception_id=exception_id,
        payload=payload
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception not found."
        )

    return result


@router.patch("/{exception_id}/assign")
def assign_exception(
    exception_id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    result = exception_controller.assign_exception(
        db=db,
        exception_id=exception_id,
        payload=payload
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception not found."
        )

    return result


@router.post("/{exception_id}/resolve")
def resolve_exception(
    exception_id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    result = exception_controller.resolve_exception(
        db=db,
        exception_id=exception_id,
        payload=payload
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception not found."
        )

    return result


@router.post("/{exception_id}/escalate")
def escalate_exception(
    exception_id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    result = exception_controller.escalate_exception(
        db=db,
        exception_id=exception_id,
        payload=payload
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception not found."
        )

    return result


@router.post("/{exception_id}/close")
def close_exception(
    exception_id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    result = exception_controller.close_exception(
        db=db,
        exception_id=exception_id,
        payload=payload
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception not found."
        )

    return result