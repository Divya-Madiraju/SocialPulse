"""Shared pytest fixtures for SocialPulse backend tests."""

import os
import tempfile
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Configure isolated SQLite database before importing app modules
_TEST_DB_DIR = tempfile.mkdtemp(prefix="socialpulse_test_")
_TEST_DB_PATH = Path(_TEST_DB_DIR) / "test.db"
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TEST_DB_PATH.as_posix()}")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("JWT_SECRET_KEY", "test-only-socialpulse-secret-key-at-least-32-chars")
os.environ.setdefault("RATE_LIMIT_REQUESTS_PER_MINUTE", "2000")

from backend.app.core.database import Base, SessionLocal, engine  # noqa: E402
from backend.app.main import create_app  # noqa: E402
from backend.app.repositories.identity import IdentityRepository  # noqa: E402


@pytest.fixture(autouse=True)
def _reset_db() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        IdentityRepository(db).ensure_default_roles()
    yield


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    app = create_app()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db_session():
    with SessionLocal() as db:
        yield db


def register_and_login(
    client: TestClient,
    *,
    email: str = "admin@socialpulse.io",
    full_name: str = "Test Admin",
    password: str = "StrongPass123!",
    organization_name: str = "Acme Analytics",
) -> dict:
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": full_name,
            "password": password,
            "organization_name": organization_name,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def auth_headers(auth_payload: dict) -> dict[str, str]:
    token = auth_payload["tokens"]["access_token"]
    return {"Authorization": f"Bearer {token}"}
