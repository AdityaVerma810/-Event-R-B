# Event Booking

An event portal where users browse events and reserve available seats.

## Features
- Register and log in (JWT)
- Create events with date, venue and capacity, then publish them
- Browse events (paginated) and view details
- Book 1 to 10 seats and cancel bookings
- View your bookings and your events
- Attendee list, visible only to the event's creator
- No overbooking, even when many people book at once

## Tech stack
| Part | Tools |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Validation | Pydantic |
| Database | SQLite, SQLAlchemy, Alembic |
| Authentication | PyJWT, pwdlib (Argon2) |
| Frontend | HTML, CSS, JavaScript |

## Setup (Windows PowerShell)
Requires Python 3.10 or newer.

1. Clone the repository and open its folder.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv venv
   venv\Scripts\activate
   ```
3. Install the packages:
   ```powershell
   pip install -r requirements.txt
   ```
4. Create your settings file:
   ```powershell
   copy .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   ```
   Paste the printed key into `.env` as `SECRET_KEY`.
5. Create the database tables:
   ```powershell
   alembic upgrade head
   ```
6. Start the app:
   ```powershell
   uvicorn app.main:app --reload
   ```

- App: http://127.0.0.1:8000
- API documentation: http://127.0.0.1:8000/docs

## API endpoints
| Method | Path | Login | Purpose |
|---|---|---|---|
| POST | `/auth/register` | No | Create an account |
| POST | `/auth/login` | No | Get a token (valid 60 minutes) |
| GET | `/auth/me` | Yes | Current user |
| GET | `/events` | No | List published events (`page`, `size`) |
| POST | `/events` | Yes | Create a draft event |
| GET | `/events/{id}` | Drafts only | Event details |
| PATCH | `/events/{id}/publish` | Creator | Publish an event |
| GET | `/events/{id}/availability` | No | Seats left |
| POST | `/events/{id}/bookings` | Yes | Book seats |
| PATCH | `/bookings/{id}/cancel` | Yes | Cancel your booking |
| GET | `/users/me/bookings` | Yes | Your bookings |
| GET | `/users/me/events` | Yes | Events you created |
| GET | `/events/{id}/attendees` | Creator | Attendee list |
| GET | `/health` | No | Health check |

## Booking rules
- The event must be published and not yet started.
- One active booking per user per event. You can book again after cancelling.
- Seats booked can never exceed capacity. Booking takes SQLite's write lock before checking seats.

## Project structure
```
app/
  main.py         starting point
  database.py     database connection
  models.py       tables
  schemas.py      validation
  security.py     passwords and tokens
  auth.py         register and login
  events.py       event APIs
  bookings.py     booking APIs
frontend/         index.html, style.css, app.js
alembic/          migrations
check_booking.py  booking rules check
```

## Testing
```powershell
python check_booking.py
```
The last line should read `last seat: won 1 refused 9`.
This script adds test users and events to the database in `.env`.

### Manual end-to-end checklist
- [ ] Register a new account
- [ ] Log out and log in again
- [ ] A wrong password shows an error
- [ ] Create an event (it is saved as a draft)
- [ ] Publish it and see it in the event list
- [ ] Book seats from a second account
- [ ] Booking the same event twice is refused
- [ ] See the booking under My bookings
- [ ] Cancel it and confirm the seats return
- [ ] The creator can see the attendee list
- [ ] The pages work at phone width
