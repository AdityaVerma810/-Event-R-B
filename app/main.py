from fastapi.staticfiles import StaticFiles

from fastapi import FastAPI

from app import auth, bookings, events

app = FastAPI(title="Event Booking API")
app.include_router(auth.router)
app.include_router(events.router)
app.include_router(bookings.router)


@app.get("/health")
def health():
    return {"status": "ok"} 

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")