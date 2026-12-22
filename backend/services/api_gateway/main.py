from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from services.api_gateway.routes import router
from services.api_gateway.scenarios.api.routes import router as scenarios_router
from services.shared.config import settings
from services.shared.middleware.request_id import RequestIdMiddleware


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    application.state.http = httpx.AsyncClient(
        timeout=httpx.Timeout(
            settings.request_timeout_seconds,
            connect=settings.connect_timeout_seconds,
        )
    )
    try:
        yield
    finally:
        await application.state.http.aclose()


def create_app() -> FastAPI:
    application = FastAPI(
        title="ShopEasy API Gateway",
        version="1.0.0",
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*", "traceparent", "tracestate", "newrelic"],
        expose_headers=["traceparent", "tracestate", "newrelic", "x-request-id"],
    )
    application.add_middleware(RequestIdMiddleware)
    application.include_router(router)
    application.include_router(scenarios_router)
    return application


app = create_app()
