# EventHub

EventHub is a Django REST Framework API for a simplified event ticketing platform. Clients can browse events, reserve seats, and cancel reservations.

## How to run the project

1. Create and activate a virtual environment (optional but recommended).
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Apply migrations:

```bash
python manage.py migrate
```

4. Start the development server:

```bash
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/`. Request logs from `RequestLoggingMiddleware` appear in the terminal for every request.

## Endpoints

### Events

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/events/` | List events. Optional filters: `status`, `venue` (case-insensitive partial match). |
| POST | `/api/events/` | Create an event. `available_seats` cannot exceed `total_seats`. |
| GET | `/api/events/{id}/` | Retrieve one event, including `reservations_count` for confirmed reservations. |
| PUT | `/api/events/{id}/` | Replace an event. |
| PATCH | `/api/events/{id}/` | Partially update an event. |
| DELETE | `/api/events/{id}/` | Delete an event. |

Example create payload:

```json
{
  "title": "PyCon India 2025",
  "venue": "NIMHANS Convention Centre, Bangalore",
  "date": "2025-09-20",
  "total_seats": 500,
  "available_seats": 500,
  "status": "upcoming"
}
```

### Reservations

| Method | Endpoint | Description |
| --- | --- | --- |
| GET | `/api/reservations/` | List reservations. Optional filter: `event_id`. |
| POST | `/api/reservations/` | Create a reservation and deduct seats from the event. |
| GET | `/api/reservations/{id}/` | Retrieve one reservation. |
| PUT | `/api/reservations/{id}/` | Replace a reservation. |
| PATCH | `/api/reservations/{id}/` | Partially update a reservation. |
| DELETE | `/api/reservations/{id}/` | Delete a reservation. |
| POST | `/api/reservations/{id}/cancel/` | Cancel a confirmed reservation and restore its seats to the event. |

Example reservation payload:

```json
{
  "event": 1,
  "attendee_name": "Priya Sharma",
  "attendee_email": "priya@example.com",
  "seats_reserved": 2
}
```

Reservations are allowed only for `upcoming` or `ongoing` events, and only when enough seats remain. Overbooking returns `400 Bad Request`. Cancelling an already cancelled reservation also returns `400`.

## Design decision

Seat deduction happens in `ReservationSerializer.create()`, in the same method that creates the reservation. Validation first checks event status and remaining seats, then `create()` writes both the lower `available_seats` value and the new reservation together. That keeps inventory changes next to the reservation write instead of splitting them across the view and serializer. Cancellation is the reverse path: the custom `cancel` action restores seats and marks the reservation `cancelled` in one request.
