from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_session
from app.controllers import data_source_controller


router = APIRouter(
    prefix="/data-sources",
    tags=["Data Sources"]
)


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_data_source(
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    try:
        return data_source_controller.create_data_source(
            db=db,
            payload=payload
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        )


@router.get("/")
def get_data_sources(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    source_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_session)
):
    return data_source_controller.get_data_sources(
        db=db,
        skip=skip,
        limit=limit,
        source_type=source_type,
        is_active=is_active
    )


@router.get("/{source_id}")
def get_data_source(
    source_id: str,
    db: Session = Depends(get_session)
):
    result = data_source_controller.get_data_source(
        db=db,
        source_id=source_id
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found."
        )

    return result


@router.put("/{source_id}")
def update_data_source(
    source_id: str,
    payload: dict[str, Any],
    db: Session = Depends(get_session)
):
    result = data_source_controller.update_data_source(
        db=db,
        source_id=source_id,
        payload=payload
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found."
        )

    return result


@router.delete("/{source_id}")
def delete_data_source(
    source_id: str,
    db: Session = Depends(get_session)
):
    result = data_source_controller.delete_data_source(
        db=db,
        source_id=source_id
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data source not found."
        )

    return {
        "message": "Data source deleted successfully."
    }


@router.post("/{source_id}/test-connection")
def test_data_source_connection(
    source_id: str,
    db: Session = Depends(get_session)
):
    return data_source_controller.test_connection(
        db=db,
        source_id=source_id
    )


@router.post("/{source_id}/activate")
def activate_data_source(
    source_id: str,
    db: Session = Depends(get_session)
):
    return data_source_controller.activate_data_source(
        db=db,
        source_id=source_id
    )


@router.post("/{source_id}/deactivate")
def deactivate_data_source(
    source_id: str,
    db: Session = Depends(get_session)
):
    return data_source_controller.deactivate_data_source(
        db=db,
        source_id=source_id
    )