from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.controllers.auth import router as auth_router
from app.controllers.ping import router as ping_router
from app.controllers.tasks import router as task_router
from infrastructure.cache import get_redis_connection
from infrastructure.database import engine


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        yield
    finally:
        await engine.dispose()
        if get_redis_connection.cache_info().currsize:
            await get_redis_connection().aclose()
            get_redis_connection.cache_clear()


app = FastAPI(lifespan=lifespan)

for router in (task_router, ping_router, auth_router):
    app.include_router(router)