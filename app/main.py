from fastapi import FastAPI

from app import auth, events

app = FastAPI(title="Event Booking API")
app.include_router(auth.router)
app.include_router(events.router)


@app.get("/health")
def health():
    return {"status": "ok"}