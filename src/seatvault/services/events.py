from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from seatvault.db.models import BookingSeat, Event, Seat
from seatvault.schemas import EventCreate, SeatOut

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


ACTIVE_STATUSES = ("PENDING_PAYMENT", "CONFIRMED")


async def get_seat_map(session: AsyncSession, event_id: UUID) -> list[SeatOut] | None:
    event = await session.get(Event, event_id)
    if event is None:
        return None

    stmt = (
        select(Seat, BookingSeat.status)
        .outerjoin(
            BookingSeat,
            and_(
                BookingSeat.seat_id == Seat.id,
                BookingSeat.status.in_(ACTIVE_STATUSES),
            ),
        )
        .where(Seat.event_id == event_id)
        .order_by(Seat.row_label, Seat.seat_number)
    )
    rows = (await session.execute(stmt)).all()

    return [
        SeatOut(
            id=seat.id,
            section=seat.section,
            row_label=seat.row_label,
            seat_number=seat.seat_number,
            price_cents=seat.price_cents,
            status=status or "AVAILABLE",
        )
        for seat, status in rows
    ]
