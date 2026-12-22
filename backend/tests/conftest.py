import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_fd, _db_path = tempfile.mkstemp(suffix=".db")
os.close(_fd)

os.environ["OPENAI_API_KEY"] = ""
os.environ["DATA_DIR"] = str(Path(__file__).resolve().parent / "_data")
os.environ["DATABASE_URL"] = f"sqlite:///{_db_path}"
os.environ["JWT_SECRET"] = "test-secret-reviewlens-do-not-use"
os.environ["JWT_EXPIRE_MINUTES"] = "120"
os.environ["SEED_ON_STARTUP"] = "false"
os.environ["AUTH_DEV_EXPOSE_OTP"] = "true"
os.environ["SMTP_HOST"] = ""
os.environ["SMTP_USER"] = ""
os.environ["SMTP_PASSWORD"] = ""
os.environ["CORS_ORIGINS"] = "http://localhost:5173"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, SessionLocal, engine, init_db
from app.main import app


@pytest.fixture(autouse=True)
def _fresh_db():
    Base.metadata.drop_all(bind=engine)
    init_db()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def signup(client: TestClient, email="alice@example.com", password="Password123", name="Alice"):
    res = client.post("/api/auth/signup", json={"email": email, "password": password, "name": name})
    assert res.status_code == 200, res.text
    data = res.json()
    return data["access_token"], data["user"]


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
