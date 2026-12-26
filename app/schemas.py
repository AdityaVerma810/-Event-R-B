from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, NaiveDatetime, field_validator


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class EventCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=2000)
    venue: str = Field(min_length=1, max_length=200)
    starts_at: NaiveDatetime  # local time, e.g. 2027-01-10T18:00
    capacity: int = Field(gt=0, le=100000)

    @field_validator("starts_at")
    @classmethod
    def must_be_future(cls, value: datetime) -> datetime:
        if value <= datetime.now():
            raise ValueError("starts_at must be in the future")
        return value


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    venue: str
    starts_at: datetime
    capacity: int
    is_published: bool
    created_by: int


class EventPage(BaseModel):
    items: list[EventOut]
    total: int
    page: int
    size: int



class BookingCreate(BaseModel):
    seats: int = Field(gt=0, le=10)


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    user_id: int
    seats: int
    status: str
    booked_at: datetime


class AttendeeOut(BaseModel):
    name: str
    email: EmailStr
    seats: int
    