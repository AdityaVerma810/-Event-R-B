from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Event, User
from app.schemas import EventCreate, EventOut, EventPage
from app.security import get_current_user, get_optional_user

router = APIRouter(prefix="/events", tags=["events"])


@router.get("", response_model=EventPage)
def list_events(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    published = Event.is_published.is_(True)
    total = db.scalar(select(func.count()).select_from(Event).where(published))
    items = db.scalars(
        select(Event)
        .where(published)
        .order_by(Event.starts_at, Event.id)
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    return {"items": items, "total": total, "page": page, "size": size}


@router.post("", response_model=EventOut, status_code=201)
def create_event(
    data: EventCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = Event(**data.model_dump(), created_by=user.id)
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/{event_id}", response_model=EventOut)
def get_event(
    event_id: int,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    event = db.get(Event, event_id)
    # drafts are visible only to their creator
    if event is None or (not event.is_published and (user is None or user.id != event.created_by)):
        raise HTTPException(404, "Event not found")
    return event


@router.patch("/{event_id}/publish", response_model=EventOut)
def publish_event(
    event_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    event = db.get(Event, event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    if event.created_by != user.id:
        raise HTTPException(403, "Only the creator can publish this event")
    event.is_published = True
    db.commit()
    db.refresh(event)
    return event