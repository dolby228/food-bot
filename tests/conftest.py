import pytest
import bot.models.database as db_module
from bot.models.database import init_db


@pytest.fixture
async def db(tmp_path, monkeypatch):
    path = str(tmp_path / "test.db")
    monkeypatch.setattr(db_module, "DB_PATH", path)
    await init_db()
    yield path
