import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv
from sqlalchemy.engine import URL

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@dataclass(frozen=True)
class Settings:
    secret_key: str = field(
        default_factory=lambda: os.getenv("SECRET_KEY") or secrets.token_urlsafe(64)
    )
    algorithm: str = "HS256"
    access_token_expire_minutes: int = field(
        default_factory=lambda: int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    )
    google_client_id: str = field(
        default_factory=lambda: os.getenv("GOOGLE_CLIENT_ID", "")
    )
    google_client_secret: str = field(
        default_factory=lambda: os.getenv("GOOGLE_CLIENT_SECRET", "")
    )
    google_redirect_uri: str = field(
        default_factory=lambda: os.getenv(
            "GOOGLE_REDIRECT_URI",
            "http://localhost:8000/auth/google/callback",
        )
    )
    yandex_client_id: str = field(
        default_factory=lambda: os.getenv("YANDEX_CLIENT_ID", "")
    )
    yandex_client_secret: str = field(
        default_factory=lambda: os.getenv("YANDEX_CLIENT_SECRET", "")
    )
    yandex_redirect_uri: str = field(
        default_factory=lambda: os.getenv(
            "YANDEX_REDIRECT_URI",
            "http://localhost:8000/auth/yandex/callback",
        )
    )
    db_user: str = field(default_factory=lambda: os.getenv("DB_USER", "postgres"))
    db_password: str = field(
        default_factory=lambda: os.getenv("DB_PASSWORD", "password")
    )
    db_host: str = field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    db_port: int = field(
        default_factory=lambda: int(os.getenv("DB_PORT", "5432"))
    )
    db_name: str = field(default_factory=lambda: os.getenv("DB_NAME", "pomodoro"))
    test_database_url: str = field(
        default_factory=lambda: os.getenv(
            "TEST_DATABASE_URL",
            "postgresql+asyncpg://test:test@localhost:5433/test_db",
        )
    )
    cache_host: str = field(
        default_factory=lambda: os.getenv("CACHE_HOST", "localhost")
    )
    cache_port: int = field(
        default_factory=lambda: int(os.getenv("CACHE_PORT", "6379"))
    )
    cache_db: int = field(default_factory=lambda: int(os.getenv("CACHE_DB", "0")))
    cache_password: str | None = field(
        default_factory=lambda: os.getenv("CACHE_PASSWORD")
    )
    celery_broker_db: int = field(
        default_factory=lambda: int(os.getenv("CELERY_BROKER_DB", "1"))
    )
    celery_result_db: int = field(
        default_factory=lambda: int(os.getenv("CELERY_RESULT_DB", "2"))
    )
    celery_timezone: str = field(
        default_factory=lambda: os.getenv("CELERY_TIMEZONE", "UTC")
    )

    def __post_init__(self) -> None:
        if len(self.secret_key.encode("utf-8")) < 32:
            raise ValueError("SECRET_KEY must contain at least 32 bytes")
        if self.access_token_expire_minutes < 1:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")
        if min(self.cache_db, self.celery_broker_db, self.celery_result_db) < 0:
            raise ValueError("Redis database numbers must be non-negative")

    @property
    def db_url(self) -> str:
        return URL.create(
            "postgresql+asyncpg",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        ).render_as_string(hide_password=False)

    @property
    def cache_url(self) -> str:
        return self._redis_url(self.cache_db)

    @property
    def celery_broker_url(self) -> str:
        return self._redis_url(self.celery_broker_db)

    @property
    def celery_result_backend_url(self) -> str:
        return self._redis_url(self.celery_result_db)

    def _redis_url(self, database: int) -> str:
        auth = ""
        if self.cache_password:
            auth = f":{quote(self.cache_password, safe='')}@"
        return f"redis://{auth}{self.cache_host}:{self.cache_port}/{database}"


settings = Settings()
