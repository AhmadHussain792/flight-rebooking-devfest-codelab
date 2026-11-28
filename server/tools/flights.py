"""Read tools about flights."""
from mcp.server.mcpserver.exceptions import ToolError

from server import db
from server.tools import MAX_ROWS, compact


def get_disrupted_flights(after_time: str = "00:00") -> str:
    """List flights that are cancelled or delayed, departing at or after a time (HH:MM means today, 4 Dec;
    or give YYYY-MM-DDTHH:MM). For each flight: flight number, destination, departure and arrival time,
    status, and how many passengers are on it (confirmed bookings plus people rebooked onto it)."""
    try:
        since = db.parse_time(after_time, default=f"{db.TODAY}T00:00")
    except ValueError as e:
        raise ToolError(str(e)) from e
    with db.connect() as conn:
        rows = conn.execute(
            """SELECT f.flight_no, f.destination, f.dep_time, f.arr_time, f.status,
                      (SELECT COUNT(*) FROM bookings b WHERE b.flight_no = f.flight_no AND b.status = 'CONFIRMED')
                      + (SELECT COUNT(*) FROM rebooking_requests r
                         WHERE r.new_flight = f.flight_no AND r.status != 'REJECTED') AS passengers
               FROM flights f
               WHERE f.status IN ('CANCELLED', 'DELAYED') AND f.dep_time >= ?
               ORDER BY f.dep_time LIMIT ?""",
            (since, MAX_ROWS),
        ).fetchall()
    return compact({"after": since, "flights": [dict(r) for r in rows]})


def find_available_seats(destination: str, earliest_time: str = "") -> str:
    """Find flights to a destination (airport code like NRT, SIN, TPE, or a city name) that leave at or
    after a time and still have free seats. HH:MM means today, 4 Dec, so later flights tomorrow are
    included. Returns flight number, departure and arrival time, status and seats_free, earliest first."""
    code = db.airport_code(destination)
    try:
        since = db.parse_time(earliest_time)
    except ValueError as e:
        raise ToolError(str(e)) from e
    with db.connect() as conn:
        rows = conn.execute(
            """SELECT flight_no, destination, dep_time, arr_time, status, seats_free FROM flights
               WHERE destination = ? AND status != 'CANCELLED' AND seats_free > 0 AND dep_time >= ?
               ORDER BY dep_time LIMIT 10""",
            (code, since),
        ).fetchall()
    return compact({"destination": code, "from": since, "flights": [dict(r) for r in rows]})
