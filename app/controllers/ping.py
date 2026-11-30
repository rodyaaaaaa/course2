from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.dependencies.services import get_health_service
from app.services.health import HealthService

router = APIRouter(prefix="/ping", tags=["ping"])


@router.get("/db")
async def ping_db(
    health_service: Annotated[HealthService, Depends(get_health_service)],
):
    try:
        await health_service.check_database()
        return {"message": "postgres is available"}
    except (OSError, SQLAlchemyError) as exc:
        return JSONResponse(
            status_code=503,
            content={"message": "postgres is unavailable", "detail": str(exc)},
        )


@router.get("/app")
async def ping_app():
    return {"text": "app is working"}