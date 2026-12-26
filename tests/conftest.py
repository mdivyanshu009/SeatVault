import asyncio
import os
import subprocess
import sys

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