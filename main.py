from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from cache.accessor import get_redis_connection
from database import engine

try:
    from . import routers
except ImportError:
    from __init__ import routers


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

for router in routers:
    app.include_router(router)