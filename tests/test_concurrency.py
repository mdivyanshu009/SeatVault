import asyncio


def active_seat_duplicates(db):
    return db.execute(
        "select seat_id, count(*) from booking_seats"
        " where status in ('PENDING_PAYMENT', 'CONFIRMED')"
        " group by seat_id having count(*) > 1"
    ).fetchall()


async def test_opposite_order_race_has_one_winner(checkout, seat_ids, db):
    a1, a2 = seat_ids["A1"], seat_ids["A2"]
    results = await asyncio.gather(
        checkout("alice", [a1, a2]),
        checkout("bob", [a2, a1]),
    )
    codes = sorted(r.status_code for r in results)
    assert codes == [201, 409]
    assert active_seat_duplicates(db) == []
    active = db.execute(
        "select count(*) from booking_seats where status = 'PENDING_PAYMENT'"
    ).fetchone()[0]
    assert active == 2


async def test_many_users_one_seat(checkout, seat_ids, db):
    users = [f"user{n}" for n in range(10)]
    results = await asyncio.gather(*(checkout(u, [seat_ids["C5"]]) for u in users))
    codes = sorted(r.status_code for r in results)
    assert codes == [201] + [409] * 9
    assert active_seat_duplicates(db) == []


async def test_storm_of_opposite_orders(checkout, seat_ids, db):
    a1, a2 = seat_ids["A1"], seat_ids["A2"]
    calls = []
    for n in range(10):
        seats = [a1, a2] if n % 2 == 0 else [a2, a1]
        calls.append(checkout(f"user{n}", seats))
    results = await asyncio.gather(*calls)
    codes = sorted(r.status_code for r in results)
    assert codes == [201] + [409] * 9
    assert active_seat_duplicates(db) == []


async def test_different_seats_do_not_block_each_other(checkout, seat_ids):
    results = await asyncio.gather(
        checkout("alice", [seat_ids["A1"], seat_ids["A2"]]),
        checkout("bob", [seat_ids["B1"], seat_ids["B2"]]),
    )
    assert [r.status_code for r in results] == [201, 201]
