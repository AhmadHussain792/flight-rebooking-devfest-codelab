"""SQLite access for the airline server. One small file, rebuilt from seed.sql by ./reset.sh."""
from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED = HERE / "db" / "seed.sql"
DB_PATH = Path(os.environ.get("AIRLINE_DB", HERE / "db" / "airline.db"))

# The story's clock: Friday 4 Dec 2026, 17:40 in Hong Kong.
TODAY = "2026-12-04"
NOW = f"{TODAY}T17:40"

CITY_TO_CODE = {"tokyo": "NRT", "narita": "NRT", "singapore": "SIN", "taipei": "TPE", "hong kong": "HKG"}


@contextmanager
def connect(path: Path | None = None, write: bool = False):
    """Open the database for one tool call and always close it. Rows behave like dicts.

    write=True takes the write lock first, so parallel tool calls queue up instead of clashing.
    """
    p = Path(path or os.environ.get("AIRLINE_DB", DB_PATH))
    if not p.exists():
        reset(p)
    conn = sqlite3.connect(p, timeout=15, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
    try:
        yield conn
        conn.execute("COMMIT")
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def reset(path: Path | None = None) -> Path:
    """Rebuild the database from the seed file."""
    p = Path(path or os.environ.get("AIRLINE_DB", DB_PATH))
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p)
    try:
        conn.executescript(SEED.read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()
    return p


def parse_time(value: str | None, default: str = NOW) -> str:
    """Accept '19:00', '2026-12-05 08:00' or '2026-12-05T08:00'. Bare times mean today (4 Dec)."""
    v = (value or "").strip()
    if not v:
        return default
    v = v.replace(" ", "T")
    if len(v) <= 5 and ":" in v:
        h, m = v.split(":")
        v = f"{TODAY}T{int(h):02d}:{int(m):02d}"
    try:
        return datetime.fromisoformat(v).strftime("%Y-%m-%dT%H:%M")
    except ValueError as e:
        raise ValueError(f"Could not read the time '{value}'. Use HH:MM or YYYY-MM-DDTHH:MM.") from e


def airport_code(value: str) -> str:
    v = (value or "").strip()
    return CITY_TO_CODE.get(v.lower(), v.upper())


def next_id(conn: sqlite3.Connection, table: str, column: str, prefix: str) -> str:
    n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] + 1
    while conn.execute(f"SELECT 1 FROM {table} WHERE {column} = ?", (f"{prefix}{n:04d}",)).fetchone():
        n += 1
    return f"{prefix}{n:04d}"


if __name__ == "__main__":
    print(f"Seeded {reset()}")
