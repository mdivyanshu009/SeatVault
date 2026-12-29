from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from seatvault.db.models import Booking, BookingSeat, Event, Seat
from seatvault.schemas import BookingOut, CheckoutRequest

ACTIVE_STATUSES = ("PENDING_PAYMENT", "CONFIRMED")
HOLD_SECONDS = 300


class EventNotFound(Exception):
    pass


class SeatNotFound(Exception):
    pass


class SeatsTaken(Exception):
    def __init__(self, seat_ids):
        self.seat_ids = seat_ids


async def checkout(
    session: AsyncSession, user_id: str, data: CheckoutRequest
) -> BookingOut:
    event = await session.get(Event, data.event_id)
    if event is None:
        raise EventNotFound()

    # always lock in ascending id order so two checkouts can never wait on each other
    seat_ids = sorted(data.seat_ids)
    stmt = (
        select(Seat)
        .where(Seat.event_id == data.event_id, Seat.id.in_(seat_ids))
        .order_by(Seat.id)
        .with_for_update()
    )
    seats = (await session.execute(stmt)).scalars().all()
    if len(seats) != len(seat_ids):
        await session.rollback()
        raise SeatNotFound()

    stmt = select(BookingSeat.seat_id).where(
        BookingSeat.seat_id.in_(seat_ids),
        BookingSeat.status.in_(ACTIVE_STATUSES),
    )
    taken = (await session.execute(stmt)).scalars().all()
    if taken:
        await session.rollback()
        raise SeatsTaken(sorted(taken))

    booking = Booking(
        event_id=data.event_id,
        user_id=user_id,
        status="PENDING_PAYMENT",
        total_cents=sum(seat.price_cents for seat in seats),
        hold_expires_at=datetime.now(UTC) + timedelta(seconds=HOLD_SECONDS),
    )
    session.add(booking)
    await session.flush()
    session.add_all(
        BookingSeat(
            booking_id=booking.id,
            event_id=data.event_id,
            seat_id=seat.id,
            status="PENDING_PAYMENT",
        )
        for seat in seats
    )
    try:
        await session.commit()
    except IntegrityError as err:
        await session.rollback()
        raise SeatsTaken(seat_ids) from err
    await session.refresh(booking)

    return BookingOut(
        id=booking.id,
        event_id=booking.event_id,
        user_id=booking.user_id,
        status=booking.status,
        total_cents=booking.total_cents,
        hold_expires_at=booking.hold_expires_at,
        created_at=booking.created_at,
        seat_ids=seat_ids,
    )
