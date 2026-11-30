from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from database import engine

router = APIRouter(prefix="/ping", tags=["ping"])


@router.get("/db")
async def ping_db():
    try:
        async with engine.connect() as connection:
            result = await connection.execute(text("SELECT 1"))
            result.scalar_one()
        return {"message": "postgres is available"}
    except SQLAlchemyError as exc:
        return JSONResponse(
            status_code=503,
            content={"message": "postgres is unavailable", "detail": str(exc)},
        )


@router.get("/app")
async def ping_app():
    return {"text": "app is working"}