import logging

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from seatvault.db.engine import get_session

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/healthz")
async def healthz():
    return {"status": "ok"}


@router.get("/readyz")
async def readyz(response: Response, session: AsyncSession = Depends(get_session)):
    try:
        await session.execute(text("select 1"))
    except Exception:
        logger.warning("readyz: postgres check failed", exc_info=True)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "unavailable", "postgres": "down"}
    return {"status": "ok", "postgres": "up"}
