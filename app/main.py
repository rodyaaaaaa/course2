from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.settings import settings
from app.controllers.email import router as email_router
from app.controllers.ping import router as ping_router
from app.tasks.router import router as task_router
from app.users.router import router as auth_router
from app.users.email_publisher import EmailPublisher
from infrastructure.cache import get_redis_connection
from infrastructure.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    email_publisher = await EmailPublisher.connect(settings.rabbitmq_url)
    app.state.email_publisher = email_publisher
    try:
        yield
    finally:
        await email_publisher.close()
        await engine.dispose()
        if get_redis_connection.cache_info().currsize:
            await get_redis_connection().aclose()
            get_redis_connection.cache_clear()


app = FastAPI(lifespan=lifespan)

for router in (task_router, ping_router, auth_router, email_router):
    app.include_router(router)