from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.controllers import report_controller


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


@router.get("/dashboard")
def get_dashboard_summary(
    db: Session = Depends(get_session)
):
    return report_controller.get_dashboard_summary(db=db)


@router.get("/reconciliation/{reconciliation_id}")
def get_reconciliation_report(
    reconciliation_id: str,
    db: Session = Depends(get_session)
):
    return report_controller.get_reconciliation_report(
        db=db,
        reconciliation_id=reconciliation_id
    )


@router.get("/runs/{run_id}")
def get_run_report(
    run_id: str,
    db: Session = Depends(get_session)
):
    return report_controller.get_run_report(
        db=db,
        run_id=run_id
    )


@router.get("/exceptions")
def get_exception_report(
    reconciliation_id: Optional[str] = None,
    exception_status: Optional[str] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_session)
):
    return report_controller.get_exception_report(
        db=db,
        reconciliation_id=reconciliation_id,
        exception_status=exception_status,
        severity=severity
    )


@router.get("/transactions")
def get_transaction_report(
    reconciliation_id: Optional[str] = None,
    run_id: Optional[str] = None,
    matching_status: Optional[str] = None,
    db: Session = Depends(get_session)
):
    return report_controller.get_transaction_report(
        db=db,
        reconciliation_id=reconciliation_id,
        run_id=run_id,
        matching_status=matching_status
    )


@router.get("/runs/{run_id}/download")
def download_run_report(
    run_id: str,
    file_format: str = Query("xlsx", pattern="^(xlsx|csv)$"),
    db: Session = Depends(get_session)
):
    return report_controller.download_run_report(
        db=db,
        run_id=run_id,
        file_format=file_format
    )