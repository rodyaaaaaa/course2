from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import sentry_sdk
from aiokafka import AIOKafkaProducer
from fastapi import FastAPI

from app.controllers.email import router as email_router
from app.controllers.ping import router as ping_router
from app.kafka_topics import ensure_email_topics
from app.settings import settings
from app.tasks.category_router import router as category_router
from app.tasks.router import router as task_router
from app.users.email_publisher import EmailPublisher
from app.users.router import router as auth_router
from infrastructure.cache import get_redis_connection
from infrastructure.database import engine

if settings.sentry_dsn:
    sentry_sdk.init(
        dsn=settings.sentry_dsn,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        environment=settings.sentry_environment,
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    await ensure_email_topics(settings.kafka_bootstrap_servers)
    producer = AIOKafkaProducer(bootstrap_servers=settings.kafka_bootstrap_servers)
    await producer.start()
    app.state.email_publisher = EmailPublisher(producer)
    try:
        yield
    finally:
        await producer.stop()
        await engine.dispose()
        if get_redis_connection.cache_info().currsize:
            await get_redis_connection().aclose()
            get_redis_connection.cache_clear()


app = FastAPI(lifespan=lifespan)

for router in (task_router, category_router, ping_router, auth_router, email_router):
    app.include_router(router)
