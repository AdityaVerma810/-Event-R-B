import uuid
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def new_user():
    email = uuid.uuid4().hex + "@example.com"
    client.post("/auth/register", json={"name": "Test", "email": email, "password": "secret123"})
    token = client.post("/auth/login", data={"username": email, "password": "secret123"}).json()["access_token"]
    return {"Authorization": "Bearer " + token}


def new_event(owner, capacity):
    event = client.post("/events", headers=owner, json={
        "title": "Test event", "description": "Demo", "venue": "Hall A",
        "starts_at": "2027-12-01T18:00", "capacity": capacity}).json()
    client.patch(f"/events/{event['id']}/publish", headers=owner)
    return f"/events/{event['id']}"


owner, guest = new_user(), new_user()
url = new_event(owner, capacity=2)

booking = client.post(url + "/bookings", headers=guest, json={"seats": 2})
print("book:", booking.status_code)
print("book twice:", client.post(url + "/bookings", headers=guest, json={"seats": 1}).status_code)
print("sold out:", client.post(url + "/bookings", headers=owner, json={"seats": 1}).status_code)
print("my bookings:", len(client.get("/users/me/bookings", headers=guest).json()))
print("attendees (owner):", len(client.get(url + "/attendees", headers=owner).json()))
print("attendees (guest):", client.get(url + "/attendees", headers=guest).status_code)
print("cancel:", client.patch(f"/bookings/{booking.json()['id']}/cancel", headers=guest).status_code)

# 10 people try to take the last seat at the same moment
url = new_event(owner, capacity=1)
people = [new_user() for _ in range(10)]
with ThreadPoolExecutor(10) as pool:
    codes = list(pool.map(lambda h: client.post(url + "/bookings", headers=h, json={"seats": 1}).status_code, people))
print("last seat: won", codes.count(201), "refused", codes.count(409))