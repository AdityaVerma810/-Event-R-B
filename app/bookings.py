from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Booking, Event, User
from app.schemas import AttendeeOut, BookingCreate, BookingOut, EventOut
from app.security import get_current_user

router = APIRouter(tags=["bookings"])


@router.post("/events/{event_id}/bookings", response_model=BookingOut, status_code=201)
def book_seats(
    event_id: int,
    data: BookingCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # A write that changes nothing. It takes SQLite's write lock, so other
    # bookings wait here until this one is committed.
    db.execute(update(Event).where(Event.id == event_id).values(capacity=Event.capacity))

    event = db.get(Event, event_id)
    if event is None or not event.is_published:
        raise HTTPException(404, "Event not found")
    if event.starts_at <= datetime.now():
        raise HTTPException(409, "Event has already started")

    existing = db.scalar(
        select(Booking).where(
            Booking.event_id == event_id,
            Booking.user_id == user.id,
            Booking.status == "confirmed",
        )
    )
    if existing:
        raise HTTPException(409, "You already have a booking for this event")

    booked = db.scalar(
        select(func.coalesce(func.sum(Booking.seats), 0)).where(
            Booking.event_id == event_id, Booking.status == "confirmed"
        )
    )
    available = event.capacity - booked
    if data.seats > available:
        raise HTTPException(409, f"Only {available} seats left")

    booking = Booking(event_id=event_id, user_id=user.id, seats=data.seats)
    db.add(booking)
    db.commit()
    db.refresh(booking)
    return booking


@router.patch("/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    booking = db.get(Booking, booking_id)
    if booking is None or booking.user_id != user.id:
        raise HTTPException(404, "Booking not found")
    if booking.status == "cancelled":
        raise HTTPException(409, "Booking is already cancelled")
    booking.status = "cancelled"
    db.commit()
    db.refresh(booking)
    return booking


@router.get("/users/me/bookings", response_model=list[BookingOut])
def my_bookings(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(
        select(Booking).where(Booking.user_id == user.id).order_by(Booking.id.desc())
    ).all()


@router.get("/events/{event_id}/attendees", response_model=list[AttendeeOut])
def attendees(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    if event.created_by != user.id:
        raise HTTPException(403, "Only the creator can see attendees")
    bookings = db.scalars(
        select(Booking).where(Booking.event_id == event_id, Booking.status == "confirmed")
    ).all()
    return [{"name": b.user.name, "email": b.user.email, "seats": b.seats} for b in bookings]



@router.get("/events/{event_id}/availability")
def availability(event_id: int, db: Session = Depends(get_db)):
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    booked = db.scalar(
        select(func.coalesce(func.sum(Booking.seats), 0)).where(
            Booking.event_id == event_id, Booking.status == "confirmed"
        )
    )
    return {"available": event.capacity - booked}


@router.get("/users/me/events", response_model=list[EventOut])
def my_events(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(
        select(Event).where(Event.created_by == user.id).order_by(Event.id.desc())
    ).all()