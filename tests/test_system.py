from seatvault.db.engine import get_session
from seatvault.main import app


class FakeSession:
    async def execute(self, *args):
        raise ConnectionError("db is down")


async def fake_session():
    yield FakeSession()


async def test_healthz(client):
    resp = await client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


async def test_readyz_ok(client):
    resp = await client.get("/readyz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "postgres": "up"}


async def test_readyz_503_when_db_down(client):
    app.dependency_overrides[get_session] = fake_session
    resp = await client.get("/readyz")
    assert resp.status_code == 503
    assert resp.json()["postgres"] == "down"


async def test_healthz_ok_when_db_down(client):
    app.dependency_overrides[get_session] = fake_session
    resp = await client.get("/healthz")
    assert resp.status_code == 200
