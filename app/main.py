from fastapi import FastAPI

from app import auth

app = FastAPI(title="Event Booking API")
app.include_router(auth.router)


@app.get("/health")
def health():
    return {"status": "ok"}