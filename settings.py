import os
from dataclasses import dataclass, field
from urllib.parse import quote

from sqlalchemy.engine import URL


@dataclass(frozen=True)
class Settings:
    db_user: str = field(default_factory=lambda: os.getenv("DB_USER", "postgres"))
    db_password: str = field(
        default_factory=lambda: os.getenv("DB_PASSWORD", "password")
    )
    db_host: str = field(default_factory=lambda: os.getenv("DB_HOST", "localhost"))
    db_port: int = field(
        default_factory=lambda: int(os.getenv("DB_PORT", "5432"))
    )
    db_name: str = field(default_factory=lambda: os.getenv("DB_NAME", "pomodoro"))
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

    @property
    def db_url(self) -> str:
        return URL.create(
            "postgresql+psycopg2",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        ).render_as_string(hide_password=False)

    @property
    def cache_url(self) -> str:
        auth = ""
        if self.cache_password:
            auth = f":{quote(self.cache_password, safe='')}@"
        return f"redis://{auth}{self.cache_host}:{self.cache_port}/{self.cache_db}"


settings = Settings()
