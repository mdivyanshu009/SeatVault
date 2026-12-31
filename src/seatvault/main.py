from fastapi import FastAPI

from seatvault.routes import bookings, events, system

app = FastAPI(title="SeatVault")
app.include_router(system.router)
app.include_router(events.router)
app.include_router(bookings.router)
