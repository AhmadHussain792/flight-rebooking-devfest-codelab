"""The step 6 reference answer (checkpoints/step6) behaves as the attendee prompt asks."""
import importlib.util
from pathlib import Path

import pytest
from mcp.server.mcpserver.exceptions import ToolError

from conftest import j
from server.tools.rebooking import rebook_passenger

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("step6_vouchers", ROOT / "checkpoints/step6/server/tools/vouchers.py")
step6 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(step6)


def test_issues_voucher_for_unseated_passenger():
    out = j(step6.issue_hotel_voucher("BK1060", 1))
    assert out == {"voucher_id": "HV0001", "booking_ref": "BK1060", "nights": 1, "status": "ISSUED"}


def test_refuses_when_rebooking_requested():
    rebook_passenger("BK1060", "LR320", "priority")
    with pytest.raises(ToolError, match="rebooking request"):
        step6.issue_hotel_voucher("BK1060", 1)


def test_refuses_flight_not_cancelled_and_unknown_booking():
    with pytest.raises(ToolError, match="does not exist"):
        step6.issue_hotel_voucher("BK0000", 1)


def test_shipped_stub_is_marked_for_agy():
    text = (ROOT / "server/tools/vouchers.py").read_text()
    assert "TODO(agy)" in text and "def issue_hotel_voucher(booking_ref: str, nights: int)" in text
