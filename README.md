# SeatVault

A seat reservation backend that stays correct when lots of people go for the same seats at once. Work in progress.

## Run locally

Needs Python 3.12+ and Docker.

    cp .env.example .env        # then set your own password in both places
    docker compose up -d
    pip install -e .
    alembic upgrade head
    uvicorn seatvault.main:app --reload

Open http://127.0.0.1:8000/docs.

## Status

- [x] Events and seat grid, seat map from Postgres
- [ ] Tests and linting
- [ ] Booking checkout with row locking
- [ ] Redis seat holds
- [ ] Payment webhooks, expiry, waitlist
- [ ] Live seat map
- [ ] Metrics, load test, CI