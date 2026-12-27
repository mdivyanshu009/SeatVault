import uuid

new_event = {
    "title": "Test Concert",
    "venue": "Main Hall",
    "starts_at": "2027-03-01T19:00:00+05:30",
}


def seat_statuses(seats):
    return {f"{s['row_label']}{s['seat_number']}": s["status"] for s in seats}


async def test_create_event(client):
    resp = await client.post("/v1/events", json=new_event)
    assert resp.status_code == 201
    body = resp.json()
    assert body["title"] == "Test Concert"
    assert body["total_seats"] == 50
    assert uuid.UUID(body["id"])


async def test_create_event_with_price(client):
    resp = await client.post("/v1/events", json={**new_event, "price_cents": 1200})
    seats = (await client.get(f"/v1/events/{resp.json()['id']}/seats")).json()
    assert {s["price_cents"] for s in seats} == {1200}


async def test_naive_datetime_rejected(client, db):
    bad = {**new_event, "starts_at": "2027-03-01T19:00:00"}
    resp = await client.post("/v1/events", json=bad)
    assert resp.status_code == 422
    assert db.execute("select count(*) from events").fetchone()[0] == 0


async def test_empty_title_rejected(client, db):
    resp = await client.post("/v1/events", json={**new_event, "title": ""})
    assert resp.status_code == 422
    assert db.execute("select count(*) from events").fetchone()[0] == 0


async def test_zero_price_rejected(client):
    resp = await client.post("/v1/events", json={**new_event, "price_cents": 0})
    assert resp.status_code == 422


async def test_event_gets_50_seats(event, db):
    event_id = uuid.UUID(event["id"])
    count = db.execute(
        "select count(*) from seats where event_id = %s", (event_id,)
    ).fetchone()[0]
    assert count == 50


async def test_seat_map_all_available(client, event):
    resp = await client.get(f"/v1/events/{event['id']}/seats")
    assert resp.status_code == 200
    seats = resp.json()
    assert len(seats) == 50
    assert set(seat_statuses(seats).values()) == {"AVAILABLE"}
    assert (seats[0]["row_label"], seats[0]["seat_number"]) == ("A", 1)
    assert (seats[-1]["row_label"], seats[-1]["seat_number"]) == ("E", 10)


async def test_seat_map_shows_active_bookings(client, event, book_seat):
    book_seat(event["id"], "A", 1, "PENDING_PAYMENT")
    book_seat(event["id"], "A", 2, "CONFIRMED")
    seats = (await client.get(f"/v1/events/{event['id']}/seats")).json()
    status = seat_statuses(seats)
    assert status["A1"] == "PENDING_PAYMENT"
    assert status["A2"] == "CONFIRMED"
    assert status["A3"] == "AVAILABLE"
    assert len(seats) == 50


async def test_seat_map_ignores_cancelled_and_expired(client, event, book_seat):
    book_seat(event["id"], "B", 1, "CANCELLED")
    book_seat(event["id"], "B", 2, "EXPIRED")
    seats = (await client.get(f"/v1/events/{event['id']}/seats")).json()
    assert set(seat_statuses(seats).values()) == {"AVAILABLE"}
    assert len(seats) == 50


async def test_seat_map_unknown_event(client):
    resp = await client.get(f"/v1/events/{uuid.uuid4()}/seats")
    assert resp.status_code == 404


async def test_seat_map_bad_id(client):
    resp = await client.get("/v1/events/not-a-uuid/seats")
    assert resp.status_code == 422
