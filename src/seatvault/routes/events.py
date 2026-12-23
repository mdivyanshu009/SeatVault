from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatvault.db.engine import get_session
from seatvault.schemas import EventCreate, EventOut
from seatvault.services import events as event_service

router = APIRouter(prefix="/v1/events", tags=["events"])


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def create_event(
    body: EventCreate, session: AsyncSession = Depends(get_session)
):  
    return await event_service.create_event(session, body)