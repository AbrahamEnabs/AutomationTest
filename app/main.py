import logging
import os

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.routes.api import api_router


# ==========================================================
# APPLICATION CONFIGURATION
# ==========================================================

APP_NAME = "ReconX"

APP_DESCRIPTION = (
    "ReconX is an intelligent and configurable "
    "transaction reconciliation platform designed "
    "to automate financial transaction matching, "
    "exception management, and reconciliation reporting."
)

APP_VERSION = "1.0.0"

APP_ENVIRONMENT = os.getenv(
    "APP_ENVIRONMENT",
    "development",
)

APP_DEBUG = (
    APP_ENVIRONMENT.lower() == "development"
)

API_PREFIX = "/api/v1"


# ==========================================================
# LOGGING CONFIGURATION
# ==========================================================

logger = logging.getLogger("reconx")

if not logger.handlers:

    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO").upper(),
        format=(
            "%(asctime)s | "
            "%(levelname)s | "
            "%(name)s | "
            "%(message)s"
        ),
    )


# ==========================================================
# APPLICATION LIFESPAN
# ==========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info(
        "Starting %s application.",
        APP_NAME,
    )

    app.state.application_name = APP_NAME
    app.state.application_version = APP_VERSION

    yield

    logger.info(
        "Shutting down %s application.",
        APP_NAME,
    )


# ==========================================================
# FASTAPI APPLICATION
# ==========================================================

app = FastAPI(
    title=APP_NAME,
    description=APP_DESCRIPTION,
    version=APP_VERSION,
    debug=APP_DEBUG,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


# ==========================================================
# CORS CONFIGURATION
# ==========================================================

configured_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:8501,http://127.0.0.1:8501",
)

allowed_origins = [
    origin.strip()
    for origin in configured_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=[
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "OPTIONS",
    ],
    allow_headers=["*"],
)


# ==========================================================
# GLOBAL HTTP EXCEPTION HANDLER
# ==========================================================

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
):

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "type": "HTTP_ERROR",
                "message": str(exc.detail),
                "status_code": exc.status_code,
            },
        },
        headers=exc.headers,
    )


# ==========================================================
# REQUEST VALIDATION EXCEPTION HANDLER
# ==========================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):

    errors = []

    for error in exc.errors():

        errors.append({
            "field": ".".join(
                str(item)
                for item in error.get("loc", [])
            ),
            "message": error.get("msg"),
            "type": error.get("type"),
        })

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": {
                "type": "VALIDATION_ERROR",
                "message": "Request validation failed.",
                "details": errors,
            },
        },
    )


# ==========================================================
# GENERAL EXCEPTION HANDLER
# ==========================================================

@app.exception_handler(Exception)
async def general_exception_handler(
    request: Request,
    exc: Exception,
):

    logger.exception(
        "Unhandled application exception: %s",
        exc,
    )

    if APP_DEBUG:
        message = str(exc)
    else:
        message = (
            "An unexpected internal server error occurred."
        )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "type": "INTERNAL_SERVER_ERROR",
                "message": message,
            },
        },
    )


# ==========================================================
# ROOT ENDPOINT
# ==========================================================

@app.get(
    "/",
    tags=["System"],
    summary="Application information",
)
async def root():

    return {
        "success": True,
        "application": APP_NAME,
        "version": APP_VERSION,
        "environment": APP_ENVIRONMENT,
        "message": "Welcome to ReconX API.",
        "documentation": "/docs",
        "health": "/health",
    }


# ==========================================================
# APPLICATION HEALTH ENDPOINT
# ==========================================================

@app.get(
    "/health",
    tags=["System"],
    summary="Application health check",
)
async def health_check():

    return {
        "success": True,
        "application": APP_NAME,
        "status": "operational",
        "version": APP_VERSION,
    }


# ==========================================================
# API ROUTER REGISTRATION
# ==========================================================

app.include_router(
    api_router,
    prefix=API_PREFIX,
)


# ==========================================================
# APPLICATION ENTRY POINT
# ==========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "127.0.0.1"),
        port=int(os.getenv("PORT", "8000")),
        reload=APP_DEBUG,
    )