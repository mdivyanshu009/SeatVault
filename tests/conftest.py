import asyncio
import os
import subprocess
import sys
import uuid

import psycopg
import pytest
from httpx import ASGITransport, AsyncClient

from seatvault.config import settings

# tests use their own database so they can wipe tables freely
server_url = settings.database_url.rsplit("/", 1)[0]
test_url = server_url + "/seatvault_test"
settings.database_url = test_url


def pg_url(db_name):
    # psycopg wants a plain postgresql:// url
    return server_url.replace("+psycopg", "") + "/" + db_name


def pytest_asyncio_loop_factories(config, item):
    # psycopg async needs the selector loop on windows
    return {"selector": asyncio.SelectorEventLoop}


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    with psycopg.connect(pg_url("postgres"), autocommit=True) as conn:
        found = conn.execute(
            "select 1 from pg_database where datname = 'seatvault_test'"
        ).fetchone()
        if not found:
            conn.execute("create database seatvault_test")
    env = {**os.environ, "SEATVAULT_DATABASE_URL": test_url}
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"], env=env, check=True
    )


@pytest.fixture
def db(setup_test_db):
    with psycopg.connect(pg_url("seatvault_test"), autocommit=True) as conn:
        conn.execute(
            "truncate events, seats, bookings, booking_seats restart identity cascade"
        )
        yield conn


@pytest.fixture
async def client(db):
    from seatvault.main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
async def event(client):
    resp = await client.post(
        "/v1/events",
        json={
            "title": "Test Concert",
            "venue": "Main Hall",
            "starts_at": "2027-03-01T19:00:00+05:30",
        },
    )
    return resp.json()


@pytest.fixture
def book_seat(db):
    def book(event_id, row, number, status):
        event_id = uuid.UUID(event_id)
        booking_id = db.execute(
            "insert into bookings"
            " (id, event_id, user_id, status, total_cents, hold_expires_at)"
            " values (gen_random_uuid(), %s, 'test-user', %s, 5000,"
            " now() + interval '5 minutes') returning id",
            (event_id, status),
        ).fetchone()[0]
        seat_id = db.execute(
            "select id from seats"
            " where event_id = %s and row_label = %s and seat_number = %s",
            (event_id, row, number),
        ).fetchone()[0]
        db.execute(
            "insert into booking_seats (booking_id, event_id, seat_id, status)"
            " values (%s, %s, %s, %s)",
            (booking_id, event_id, seat_id, status),
        )

    return book


@pytest.fixture
async def seat_ids(client, event):
    resp = await client.get(f"/v1/events/{event['id']}/seats")
    return {f"{s['row_label']}{s['seat_number']}": s["id"] for s in resp.json()}


@pytest.fixture
def checkout(client, event):
    async def do(user, seats):
        return await client.post(
            "/v1/bookings/checkout",
            headers={"X-User-Id": user},
            json={"event_id": event["id"], "seat_ids": seats},
        )

    return do
