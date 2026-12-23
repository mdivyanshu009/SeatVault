from fastapi import FastAPI

from seatvault.routes import system

app = FastAPI(title="SeatVault")
app.include_router(system.router)