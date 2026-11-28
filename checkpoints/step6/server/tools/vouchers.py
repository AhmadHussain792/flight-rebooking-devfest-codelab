"""Hotel vouchers: the tool the airline adds live in step 6. The server only offers it after ./enable-vouchers.sh."""
from mcp.server.mcpserver.exceptions import ToolError

from server import db
from server.tools import compact


def issue_hotel_voucher(booking_ref: str, nights: int) -> str:
    """Give a passenger whose flight was cancelled, and who has no seat on a later flight, a hotel voucher for a number of nights."""
    ref = booking_ref.strip().upper()
    if not 1 <= int(nights) <= 3:
        raise ToolError("Refused: a voucher covers 1 to 3 nights.")
    with db.connect(write=True) as conn:
        booking = conn.execute("SELECT flight_no FROM bookings WHERE booking_ref = ?", (ref,)).fetchone()
        if booking is None:
            raise ToolError(f"Refused: booking {ref} does not exist.")
        flight = conn.execute("SELECT status FROM flights WHERE flight_no = ?", (booking["flight_no"],)).fetchone()
        if flight is None or flight["status"] != "CANCELLED":
            raise ToolError(f"Refused: the flight for booking {ref} is not cancelled.")
        if conn.execute(
            "SELECT 1 FROM rebooking_requests WHERE booking_ref = ? AND status IN ('PENDING_APPROVAL', 'APPROVED')",
            (ref,),
        ).fetchone():
            raise ToolError(f"Refused: booking {ref} already has a rebooking request, so no hotel is needed.")
        voucher_id = db.next_id(conn, "hotel_vouchers", "voucher_id", "HV")
        conn.execute("INSERT INTO hotel_vouchers VALUES (?, ?, ?, 'ISSUED')", (voucher_id, ref, int(nights)))
    return compact({"voucher_id": voucher_id, "booking_ref": ref, "nights": int(nights), "status": "ISSUED"})
