from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field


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
