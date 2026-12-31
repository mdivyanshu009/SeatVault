from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from seatvault.db.engine import get_session
from seatvault.schemas import BookingOut, CheckoutRequest
from seatvault.services import bookings as booking_service

router = APIRouter(prefix="/v1/bookings", tags=["bookings"])


@router.post(
    "/checkout", response_model=BookingOut, status_code=status.HTTP_201_CREATED
)
async def checkout(
    body: CheckoutRequest,
    x_user_id: str = Header(min_length=1),
    session: AsyncSession = Depends(get_session),
):
    try:
        return await booking_service.checkout(session, x_user_id, body)
    except booking_service.EventNotFound:
        raise HTTPException(status_code=404, detail="event not found") from None
    except booking_service.SeatNotFound:
        raise HTTPException(
            status_code=404, detail="seat not found in this event"
        ) from None
    except booking_service.SeatsTaken as err:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "some seats are already taken",
                "seat_ids": [str(s) for s in err.seat_ids],
            },
        ) from None
