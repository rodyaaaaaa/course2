from functools import lru_cache

from redis.asyncio import Redis

from app.settings import settings


@lru_cache(maxsize=1)
def get_redis_connection() -> Redis:
    return Redis.from_url(settings.cache_url, decode_responses=True)
