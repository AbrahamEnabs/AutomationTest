from fastapi import APIRouter

from app.routes.v1 import (
    data_source_routes,
    exception_routes,
    health_routes,
    reconciliation_routes,
    report_routes,
    transaction_routes
)


api_router = APIRouter(
    prefix="/api/v1"
)


api_router.include_router(
    health_routes.router
)

api_router.include_router(
    data_source_routes.router
)

api_router.include_router(
    reconciliation_routes.router
)

api_router.include_router(
    transaction_routes.router
)

api_router.include_router(
    exception_routes.router
)

api_router.include_router(
    report_routes.router
)