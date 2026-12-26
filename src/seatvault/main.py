from fastapi import FastAPI

from seatvault.routes import events, system

app = FastAPI(title="SeatVault")
app.include_router(system.router)
app.include_router(events.router)
