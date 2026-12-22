from collections.abc import Callable
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import APIRouter, FastAPI

from services.shared.middleware.request_id import RequestIdMiddleware


def create_service_app(
    title: str,
    router: APIRouter,
    initialize: Callable[[], None],
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        initialize()
        yield

    app = FastAPI(title=title, version="1.0.0", lifespan=lifespan)
    app.include_router(router)
    app.add_middleware(RequestIdMiddleware)
    return app
