from sqlalchemy.ext.asyncio import AsyncSession

from seatvault.db.models import Event, Seat
from seatvault.schemas import EventCreate

ROWS = "ABCDE"
SEATS_PER_ROW = 10


async def create_event(session: AsyncSession, data: EventCreate) -> Event:
    event = Event(
        title=data.title,
        venue=data.venue,
        starts_at=data.starts_at,
        total_seats=len(ROWS) * SEATS_PER_ROW,
    )
    session.add(event)
    await session.flush()

    session.add_all(
        Seat(
            event_id=event.id,
            section="MAIN",
            row_label=row,
            seat_number=number,
            price_cents=data.price_cents,
        )
        for row in ROWS
        for number in range(1, SEATS_PER_ROW + 1)
    )
    await session.commit()
    await session.refresh(event)
    return event