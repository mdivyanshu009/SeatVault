# SeatVault

A seat reservation backend that stays correct when lots of people go for the same
seats at once. Work in progress.

## Run locally

Needs Python 3.12+ and Docker.

    cp .env.example .env        # then set your own password in both places
    docker compose up -d
    pip install -e ".[dev]"
    alembic upgrade head
    uvicorn seatvault.main:app --reload

Open http://127.0.0.1:8000/docs.

## Booking

    POST /v1/bookings/checkout
    X-User-Id: alice
    {"event_id": "...", "seat_ids": ["...", "..."]}

Returns 201 with the booking, or 409 if any seat is already taken.

## Tests

Postgres has to be running (`docker compose up -d`). The tests use their own
`seatvault_test` database, which is created automatically.

    pytest

Lint and format check:

    ruff check .
    ruff format --check .

## Status

- [x] Events and seat grid, seat map from Postgres
- [x] Tests and linting
- [x] Booking checkout with row locking
- [ ] Redis seat holds
- [ ] Payment webhooks, expiry, waitlist
- [ ] Live seat map
- [ ] Metrics, load test, CI