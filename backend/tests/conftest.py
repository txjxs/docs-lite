import os

# Must be set before the app (and its engine) is imported.
os.environ["DATABASE_URL"] = "sqlite://"

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, select

from app.db import engine, init_db
from app.main import app
from app.models import User


@pytest.fixture(autouse=True)
def fresh_db():
    SQLModel.metadata.drop_all(engine)
    init_db()
    yield


@pytest.fixture
def session():
    with Session(engine) as s:
        yield s


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def users(session) -> dict[str, User]:
    """{'alice': User, 'bob': User, 'carol': User} from the seed."""
    return {u.name.lower(): u for u in session.exec(select(User)).all()}


def as_user(user: User) -> dict[str, str]:
    return {"X-User-Id": str(user.id)}
