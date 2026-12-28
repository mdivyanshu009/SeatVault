from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    venue: str = Field(min_length=1, max_length=200)
    starts_at: AwareDatetime
    price_cents: int = Field(default=5000, gt=0)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    venue: str
    starts_at: AwareDatetime
    total_seats: int
    created_at: AwareDatetime


class SeatOut(BaseModel):
    id: UUID
    section: str
    row_label: str
    seat_number: int
    price_cents: int
    status: str


class CheckoutRequest(BaseModel):
    event_id: UUID
    seat_ids: list[UUID] = Field(min_length=1, max_length=10)

    @field_validator("seat_ids")
    @classmethod
    def no_duplicates(cls, seat_ids):
        if len(set(seat_ids)) != len(seat_ids):
            raise ValueError("seat_ids must not repeat a seat")
        return seat_ids


class BookingOut(BaseModel):
    id: UUID
    event_id: UUID
    user_id: str
    status: str
    total_cents: int
    hold_expires_at: AwareDatetime
    created_at: AwareDatetime
    seat_ids: list[UUID]
