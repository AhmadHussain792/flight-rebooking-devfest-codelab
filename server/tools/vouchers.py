"""Hotel vouchers: the tool the airline adds live in step 6. The server only offers it after ./enable-vouchers.sh."""
from mcp.server.mcpserver.exceptions import ToolError

from server import db
from server.tools import compact


def issue_hotel_voucher(booking_ref: str, nights: int) -> str:
    """TODO(agy): write a one-sentence description in plain business language."""
    # TODO(agy): implement this tool (step 6 on the attendee page).
    raise ToolError("issue_hotel_voucher is not written yet. Do step 6, or catch up with: cp -r checkpoints/step6/* .")
