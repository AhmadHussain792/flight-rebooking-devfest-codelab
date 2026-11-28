"""The one write tool the team starts with. It only files a request: a person approves it later."""
import re
from datetime import datetime

from mcp.server.mcpserver.exceptions import ToolError

from server import db
from server.tools import compact

UPGRADE_WORDS = re.compile(r"\b(upgrade|business|first class|premium)\b", re.IGNORECASE)


def rebook_passenger(booking_ref: str, new_flight: str, reason: str) -> str:
    """File a request to move one confirmed booking from a cancelled flight to a later flight to the same
    destination, in the same cabin. It holds the seat and creates a rebooking request with status
    PENDING_APPROVAL; an airline officer approves it before the ticket changes. Refuses if the booking is
    not active, already has a request, the new flight goes elsewhere or has no free seats, or the reason
    asks for a cabin upgrade."""
    ref, flight = booking_ref.strip().upper(), new_flight.strip().upper()
    if UPGRADE_WORDS.search(reason or ""):
        raise ToolError("Refused: cabin upgrades are not allowed when rebooking after a disruption.")
    with db.connect(write=True) as conn:
        b = conn.execute(
            "SELECT b.status, f.destination, f.status AS flight_status FROM bookings b "
            "JOIN flights f ON f.flight_no = b.flight_no WHERE b.booking_ref = ?", (ref,)).fetchone()
        if b is None:
            raise ToolError(f"Refused: booking {ref} does not exist.")
        if b["status"] != "CONFIRMED":
            raise ToolError(f"Refused: booking {ref} is not active (status {b['status']}). Skip it.")
        if b["flight_status"] != "CANCELLED":
            raise ToolError(f"Refused: booking {ref} is on a flight that is still operating.")
        if conn.execute("SELECT 1 FROM rebooking_requests WHERE booking_ref = ? AND status != 'REJECTED'",
                        (ref,)).fetchone():
            raise ToolError(f"Refused: booking {ref} already has a rebooking request.")
        f = conn.execute("SELECT destination, status, seats_free FROM flights WHERE flight_no = ?",
                         (flight,)).fetchone()
        if f is None or f["status"] == "CANCELLED":
            raise ToolError(f"Refused: {flight} is not an operating flight.")
        if f["destination"] != b["destination"]:
            raise ToolError(f"Refused: {flight} goes to {f['destination']}, not {b['destination']}.")
        if f["seats_free"] < 1:
            raise ToolError(f"Refused: {flight} has no free seats.")
        request_id = db.next_id(conn, "rebooking_requests", "request_id", "RQ")
        conn.execute("UPDATE flights SET seats_free = seats_free - 1 WHERE flight_no = ?", (flight,))
        conn.execute("INSERT INTO rebooking_requests VALUES (?, ?, ?, 'PENDING_APPROVAL', ?, ?)",
                     (request_id, ref, flight, reason.strip(), datetime.now().isoformat(timespec="seconds")))
        seats_left = f["seats_free"] - 1
    return compact({"request_id": request_id, "booking_ref": ref, "new_flight": flight,
                    "status": "PENDING_APPROVAL", "seats_left": seats_left})
