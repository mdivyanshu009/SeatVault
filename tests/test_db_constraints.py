import psycopg
import pytest


async def test_second_active_booking_rejected(event, book_seat):
    book_seat(event["id"], "A", 1, "PENDING_PAYMENT")
    with pytest.raises(psycopg.errors.UniqueViolation) as err:
        book_seat(event["id"], "A", 1, "CONFIRMED")
    assert err.value.diag.constraint_name == "uq_active_seat"


async def test_rebook_after_cancel(event, book_seat, db):
    book_seat(event["id"], "A", 1, "PENDING_PAYMENT")
    db.execute("update booking_seats set status = 'CANCELLED'")
    book_seat(event["id"], "A", 1, "PENDING_PAYMENT")
    count = db.execute("select count(*) from booking_seats").fetchone()[0]
    assert count == 2


async def test_old_rows_dont_block_one_active_row(event, book_seat):
    book_seat(event["id"], "C", 3, "CANCELLED")
    book_seat(event["id"], "C", 3, "EXPIRED")
    book_seat(event["id"], "C", 3, "CONFIRMED")


async def test_same_seat_in_another_event_is_fine(client, event, book_seat):
    other = await client.post(
        "/v1/events",
        json={
            "title": "Other Show",
            "venue": "Hall 2",
            "starts_at": "2027-04-01T19:00:00+00:00",
        },
    )
    book_seat(event["id"], "A", 1, "CONFIRMED")
    book_seat(other.json()["id"], "A", 1, "CONFIRMED")


async def test_unknown_status_rejected(event, book_seat):
    with pytest.raises(psycopg.errors.CheckViolation):
        book_seat(event["id"], "A", 1, "SOLD")
