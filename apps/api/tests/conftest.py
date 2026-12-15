import pytest
import os
from pathlib import Path

from app.db.models import Base


ROOT = Path(__file__).resolve().parents[3]
os.environ["DATABASE_URL"] = f"sqlite:///{ROOT / 'test_pokerbot.db'}"

from app.db.session import DATABASE_URL, engine  # noqa: E402


if not DATABASE_URL.startswith("sqlite:///") or "test_pokerbot.db" not in DATABASE_URL:
    raise RuntimeError(f"Tests must not run against the working database: {DATABASE_URL}")


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
