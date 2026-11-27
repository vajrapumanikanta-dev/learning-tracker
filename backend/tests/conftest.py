import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = PROJECT_ROOT / "backend"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

DATABASE_CONFIGURED = (
    "DATABASE_URL" in os.environ
    or "POSTGRES_PASSWORD" in os.environ
    or (PROJECT_ROOT / ".env").exists()
)
os.environ["LEARNING_TRACKER_TEST_DB_CONFIGURED"] = (
    "1" if DATABASE_CONFIGURED else "0"
)
if not DATABASE_CONFIGURED:
    os.environ["DATABASE_URL"] = "sqlite://"

from app.database.base import Base
import app.models  # noqa: F401


@pytest.fixture
def sqlite_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    Base.metadata.drop_all(engine)
    engine.dispose()
