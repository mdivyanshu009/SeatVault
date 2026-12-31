import uuid
from datetime import UTC, datetime


async def test_checkout_one_seat(checkout, seat_ids, event):
    resp = await checkout("alice", [seat_ids["A1"]])
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "PENDING_PAYMENT"
    assert body["user_id"] == "alice"
    assert body["event_id"] == event["id"]
    assert body["total_cents"] == 5000
    assert body["seat_ids"] == [seat_ids["A1"]]


async def test_checkout_total_and_sorted_seat_ids(checkout, seat_ids):
    wanted = [seat_ids["A3"], seat_ids["A1"], seat_ids["A2"]]
    resp = await checkout("alice", wanted)
    assert resp.status_code == 201
    body = resp.json()
    assert body["total_cents"] == 15000
    assert body["seat_ids"] == sorted(wanted)


async def test_hold_lasts_about_300_seconds(checkout, seat_ids):
    resp = await checkout("alice", [seat_ids["A1"]])
    expires = datetime.fromisoformat(resp.json()["hold_expires_at"])
    left = (expires - datetime.now(UTC)).total_seconds()
    assert 290 < left <= 300


async def test_checkout_writes_booking_rows(checkout, seat_ids, db):
    await checkout("alice", [seat_ids["A1"], seat_ids["A2"]])
    bookings = db.execute("select count(*) from bookings").fetchone()[0]
    rows = db.execute(
        "select count(*) from booking_seats where status = 'PENDING_PAYMENT'"
    ).fetchone()[0]
    assert bookings == 1
    assert rows == 2


async def test_seat_map_shows_checked_out_seats(client, event, checkout, seat_ids):
    await checkout("alice", [seat_ids["A1"], seat_ids["A2"]])
    resp = await client.get(f"/v1/events/{event['id']}/seats")
    status = {f"{s['row_label']}{s['seat_number']}": s["status"] for s in resp.json()}
    assert status["A1"] == "PENDING_PAYMENT"
    assert status["A2"] == "PENDING_PAYMENT"
    assert status["A3"] == "AVAILABLE"


async def test_taken_seat_gives_409(checkout, seat_ids):
    await checkout("alice", [seat_ids["A1"]])
    resp = await checkout("bob", [seat_ids["A1"]])
    assert resp.status_code == 409
    assert resp.json()["detail"]["seat_ids"] == [seat_ids["A1"]]


async def test_conflict_is_all_or_nothing(checkout, seat_ids, db):
    await checkout("alice", [seat_ids["A2"]])
    resp = await checkout("bob", [seat_ids["A1"], seat_ids["A2"]])
    assert resp.status_code == 409
    assert db.execute("select count(*) from bookings").fetchone()[0] == 1
    booked = db.execute("select count(*) from booking_seats").fetchone()[0]
    assert booked == 1


async def test_seat_can_be_booked_after_cancel(checkout, seat_ids, db):
    await checkout("alice", [seat_ids["A1"]])
    db.execute("update booking_seats set status = 'CANCELLED'")
    db.execute("update bookings set status = 'CANCELLED'")
    resp = await checkout("bob", [seat_ids["A1"]])
    assert resp.status_code == 201


async def test_unknown_event(client, seat_ids):
    resp = await client.post(
        "/v1/bookings/checkout",
        headers={"X-User-Id": "alice"},
        json={"event_id": str(uuid.uuid4()), "seat_ids": [seat_ids["A1"]]},
    )
    assert resp.status_code == 404


async def test_unknown_seat(checkout):
    resp = await checkout("alice", [str(uuid.uuid4())])
    assert resp.status_code == 404


async def test_seat_from_another_event(client, checkout, seat_ids):
    other = await client.post(
        "/v1/events",
        json={
            "title": "Other Show",
            "venue": "Hall 2",
            "starts_at": "2027-04-01T19:00:00+00:00",
        },
    )
    other_seats = (await client.get(f"/v1/events/{other.json()['id']}/seats")).json()
    resp = await checkout("alice", [other_seats[0]["id"]])
    assert resp.status_code == 404


async def test_missing_user_header(client, event, seat_ids):
    resp = await client.post(
        "/v1/bookings/checkout",
        json={"event_id": event["id"], "seat_ids": [seat_ids["A1"]]},
    )
    assert resp.status_code == 422


async def test_empty_seat_list(checkout):
    resp = await checkout("alice", [])
    assert resp.status_code == 422


async def test_repeated_seat(checkout, seat_ids):
    resp = await checkout("alice", [seat_ids["A1"], seat_ids["A1"]])
    assert resp.status_code == 422


async def test_too_many_seats(checkout, seat_ids):
    eleven = [seat_ids[f"A{n}"] for n in range(1, 11)] + [seat_ids["B1"]]
    resp = await checkout("alice", eleven)
    assert resp.status_code == 422
