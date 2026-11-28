import json

import pytest

from server import db


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    """Every test gets its own freshly seeded database."""
    path = tmp_path / "airline.db"
    monkeypatch.setenv("AIRLINE_DB", str(path))
    db.reset(path)
    return path


@pytest.fixture
def anyio_backend():
    return "asyncio"


def j(text):
    return json.loads(text)
