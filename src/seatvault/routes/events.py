from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatvault.db.engine import get_session
from seatvault.schemas import EventCreate, EventOut, SeatOut
from seatvault.services import events as event_service

router = APIRouter(prefix="/v1/events", tags=["events"])


@router.post("", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def create_event(
    body: EventCreate, session: AsyncSession = Depends(get_session)
):  
    return await event_service.create_event(session, body)

@router.get("/{event_id}/seats", response_model=list[SeatOut])
async def get_seats(event_id: UUID, session: AsyncSession = Depends(get_session)):
    seats = await event_service.get_seat_map(session, event_id)
    if seats is None:
        raise HTTPException(status_code=404, detail="event not found")
    return seats