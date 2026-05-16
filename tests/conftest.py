"""Pytest configuration and shared fixtures for the Food Menu bot test suite."""

import pytest

import bot.models.database as db_module
from bot.models.database import init_db


@pytest.fixture
async def db(tmp_path, monkeypatch):
    """Provide an isolated, empty SQLite database for each integration test.

    Patches bot.models.database.DB_PATH to a temporary file so that tests
    never touch the real database. The schema is created via init_db() before
    the test runs and the file is cleaned up automatically by tmp_path.
    """
    path = str(tmp_path / "test.db")
    monkeypatch.setattr(db_module, "DB_PATH", path)
    await init_db()
    yield path
