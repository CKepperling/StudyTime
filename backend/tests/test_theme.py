# AI-assisted: ChatGPT, December 9, 2026.
# Prompt summary: implement and test per-account theme persistence in StudyTime2
# based on the PM2.4 assignment and existing authentication endpoints.
"""Integration tests for user theme preference endpoints (US-002)."""
import uuid

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.db import SessionLocal
from app.main import app
from app.models.user import User
from app.schemas.user import ThemeUpdate

client = TestClient(app)
PASSWORD = "TestPassword123!"


@pytest.fixture
def account():
    email = f"theme-{uuid.uuid4().hex}@example.com"
    try:
        response = client.post("/auth/signup", json={"email": email, "password": PASSWORD})
        assert response.status_code == 201
        yield email
    finally:
        with SessionLocal() as db:
            db.query(User).filter(User.email == email).delete()
            db.commit()


def login(email):
    response = client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.mark.parametrize("theme", ["system", "light", "dark"])
def test_valid_theme_schema(theme):
    assert ThemeUpdate(theme=theme).theme == theme


def test_invalid_theme_schema():
    with pytest.raises(ValidationError):
        ThemeUpdate(theme="blue")


def test_theme_persists_after_login(account):
    headers = login(account)
    assert client.get("/auth/me", headers=headers).json()["theme"] == "system"
    response = client.patch("/auth/me/theme", headers=headers, json={"theme": "dark"})
    assert response.status_code == 200
    assert response.json()["theme"] == "dark"
    new_headers = login(account)
    assert client.get("/auth/me", headers=new_headers).json()["theme"] == "dark"
    response = client.patch("/auth/me/theme", headers=new_headers, json={"theme": "light"})
    assert response.status_code == 200
    assert client.get("/auth/me", headers=new_headers).json()["theme"] == "light"
    response = client.patch("/auth/me/theme", headers=new_headers, json={"theme": "system"})
    assert response.status_code == 200
    assert client.get("/auth/me", headers=new_headers).json()["theme"] == "system"


def test_invalid_theme_rejected(account):
    headers = login(account)
    response = client.patch("/auth/me/theme", headers=headers, json={"theme": "blue"})
    assert response.status_code == 422
    assert client.get("/auth/me", headers=headers).json()["theme"] == "system"


def test_theme_requires_login():
    assert client.patch("/auth/me/theme", json={"theme": "dark"}).status_code == 401
