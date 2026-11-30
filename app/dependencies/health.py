from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.health import HealthRepository
from app.services.health import HealthService
from infrastructure.database import get_db_session


def get_health_service(
    db: AsyncSession = Depends(get_db_session),
) -> HealthService:
    return HealthService(HealthRepository(db))
