from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.controllers import transaction_controller


router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"]
)


@router.get("/")
def get_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    reconciliation_id: Optional[str] = None,
    run_id: Optional[str] = None,
    data_source_id: Optional[str] = None,
    matching_status: Optional[str] = None,
    db: Session = Depends(get_session)
):
    return transaction_controller.get_transactions(
        db=db,
        skip=skip,
        limit=limit,
        reconciliation_id=reconciliation_id,
        run_id=run_id,
        data_source_id=data_source_id,
        matching_status=matching_status
    )


@router.get("/{transaction_id}")
def get_transaction(
    transaction_id: str,
    db: Session = Depends(get_session)
):
    result = transaction_controller.get_transaction(
        db=db,
        transaction_id=transaction_id
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found."
        )

    return result


@router.get("/{transaction_id}/matches")
def get_transaction_matches(
    transaction_id: str,
    db: Session = Depends(get_session)
):
    return transaction_controller.get_transaction_matches(
        db=db,
        transaction_id=transaction_id
    )


@router.get("/reconciliation/{reconciliation_id}/unmatched")
def get_unmatched_transactions(
    reconciliation_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_session)
):
    return transaction_controller.get_unmatched_transactions(
        db=db,
        reconciliation_id=reconciliation_id,
        skip=skip,
        limit=limit
    )


@router.get("/reconciliation/{reconciliation_id}/matched")
def get_matched_transactions(
    reconciliation_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_session)
):
    return transaction_controller.get_matched_transactions(
        db=db,
        reconciliation_id=reconciliation_id,
        skip=skip,
        limit=limit
    )