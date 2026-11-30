from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from database import engine

router = APIRouter(prefix="/ping", tags=["ping"])

@router.get("/db")
def ping_db():
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            result.scalar_one()
        return {"message": "postgres is available"}
    except Exception as exc:
        return JSONResponse(
            status_code=503,
            content={"message": "postgres is unavailable", "detail": str(exc)},
        )

@router.get("/app")
async def ping_app():
    return {"text": "app is working"}
       