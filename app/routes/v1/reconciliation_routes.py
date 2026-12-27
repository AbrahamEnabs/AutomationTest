from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.controllers import reconciliation_controller


router = APIRouter(
    prefix="/reconciliations",
    tags=["Reconciliations"]
)


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_reconciliation(
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    return reconciliation_controller.create_reconciliation(
        db=db,
        payload=payload
    )


@router.get("/")
def get_reconciliations(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    is_active: Optional[bool] = None,
    db: Session = Depends(get_session)
):
    return reconciliation_controller.get_reconciliations(
        db=db,
        skip=skip,
        limit=limit,
        is_active=is_active
    )


@router.get("/{reconciliation_id}")
def get_reconciliation(
    reconciliation_id: str,
    db: Session = Depends(get_session)
):
    result = reconciliation_controller.get_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation configuration not found."
        )

    return result


@router.put("/{reconciliation_id}")
def update_reconciliation(
    reconciliation_id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    result = reconciliation_controller.update_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id,
        payload=payload
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation configuration not found."
        )

    return result


@router.delete("/{reconciliation_id}")
def delete_reconciliation(
    reconciliation_id: str,
    db: Session = Depends(get_session)
):
    result = reconciliation_controller.delete_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation configuration not found."
        )

    return {
        "message": "Reconciliation configuration deleted successfully."
    }


@router.post("/{reconciliation_id}/run")
def start_reconciliation(
    reconciliation_id: str,
    payload: Optional[dict[str, Any]] = None,
    db: Session = Depends(get_session)
):
    return reconciliation_controller.start_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id,
        payload=payload or {}
    )


@router.get("/{reconciliation_id}/runs")
def get_reconciliation_runs(
    reconciliation_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_session)
):
    return reconciliation_controller.get_reconciliation_runs(
        db=db,
        reconciliation_id=reconciliation_id,
        skip=skip,
        limit=limit
    )


@router.get("/runs/{run_id}")
def get_reconciliation_run(
    run_id: str,
    db: Session = Depends(get_session)
):
    result = reconciliation_controller.get_reconciliation_run(
        db=db,
        run_id=run_id
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reconciliation run not found."
        )

    return result


@router.post("/{reconciliation_id}/activate")
def activate_reconciliation(
    reconciliation_id: str,
    db: Session = Depends(get_session)
):
    return reconciliation_controller.activate_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id
    )


@router.post("/{reconciliation_id}/deactivate")
def deactivate_reconciliation(
    reconciliation_id: str,
    db: Session = Depends(get_session)
):
    return reconciliation_controller.deactivate_reconciliation(
        db=db,
        reconciliation_id=reconciliation_id
    )