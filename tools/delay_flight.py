"""Delay a flight, as flight operations would. Used by ./delay-flight.sh LR103 3h."""
from __future__ import annotations

import re
import sys
from datetime import datetime, timedelta

from server import db


def delay(flight_no: str, amount: str) -> tuple[str, str]:
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*h?\s*", amount)
    if not m:
        raise ValueError(f"Use hours, like 3h (got '{amount}').")
    hours = float(m.group(1))
    with db.connect(write=True) as conn:
        row = conn.execute("SELECT dep_time, arr_time, status FROM flights WHERE flight_no = ?",
                           (flight_no.upper(),)).fetchone()
        if row is None:
            raise ValueError(f"No flight {flight_no.upper()}.")
        if row["status"] == "CANCELLED":
            raise ValueError(f"{flight_no.upper()} is cancelled, so it can't be delayed.")
        shift = lambda t: (datetime.fromisoformat(t) + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M")
        dep, arr = shift(row["dep_time"]), shift(row["arr_time"])
        conn.execute("UPDATE flights SET dep_time = ?, arr_time = ?, status = 'DELAYED' WHERE flight_no = ?",
                     (dep, arr, flight_no.upper()))
    return dep, arr


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("Usage: ./delay-flight.sh FLIGHT HOURS   e.g. ./delay-flight.sh LR103 3h")
        return 2
    try:
        dep, arr = delay(argv[1], argv[2])
    except ValueError as e:
        print(f"❌ {e}")
        return 1
    print(f"✅ {argv[1].upper()} is now DELAYED: departs {dep.replace('T', ' ')}, arrives {arr.replace('T', ' ')} local time.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
