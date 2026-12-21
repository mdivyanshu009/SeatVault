from fastapi import FastAPI

app = FastAPI(title="SeatVault")


@app.get("/healthz")
async def healthz():
    return {"status": "ok"}