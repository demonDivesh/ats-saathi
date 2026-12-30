"""FastAPI application entrypoint for ATS Saathi."""

import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import analysis, auth, health, parsing
from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.core.logging import configure_logging, log_event, request_id_var
from app.core.version import APP_VERSION
from app.database.init_db import init_database

logger = logging.getLogger("ats_saathi.http")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(debug=settings.debug)
    if settings.auto_create_tables:
        try:
            init_database()
        except Exception as exc:
            log_event(
                logger,
                logging.WARNING,
                "Database initialization deferred; guest analysis remains active",
                error=type(exc).__name__,
            )
    log_event(logger, logging.INFO, "ATS Saathi backend started", version=APP_VERSION, env=settings.app_env)
    yield
    log_event(logger, logging.INFO, "ATS Saathi backend stopping")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ATS Saathi API",
        description=(
            "Real Scores. Honest Feedback. Better Opportunities. "
            "Explainable, deterministic resume intelligence without mandatory paid AI APIs."
        ),
        version=APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Content-Disposition"],
    )

    @app.middleware("http")
    async def request_context_and_security_headers(request: Request, call_next) -> Response:  # type: ignore[no-untyped-def]
        req_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        token = request_id_var.set(req_id)
        start = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
            log_event(
                logger,
                logging.INFO,
                "HTTP request handled",
                method=request.method,
                path=request.url.path,
                duration_ms=elapsed_ms,
            )
            request_id_var.reset(token)

        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    register_exception_handlers(app)

    app.include_router(health.router)
    app.include_router(parsing.router)
    app.include_router(analysis.router)
    app.include_router(auth.router)

    return app


app = create_app()
