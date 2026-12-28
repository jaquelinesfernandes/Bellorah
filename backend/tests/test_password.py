"""Recuperação de senha e edição dos dados do salão."""

import re

import pytest
from fastapi.testclient import TestClient

from bellorah.config import Settings
from bellorah.main import create_app

from .conftest import APP_URL, registration


class FakeMailer:
    configured = True

    def __init__(self):
        self.sent: list[tuple[str, str]] = []

    def send(self, to, subject, body):
        self.sent.append((to, body))


@pytest.fixture
def mailer():
    return FakeMailer()


@pytest.fixture
def site(database, mailer):
    app = create_app(Settings(database_url=APP_URL), mailer=mailer)
    with TestClient(app, base_url="https://testserver") as client:
        assert client.post("/auth/register", json=registration("Alfa")).status_code == 201
        yield client


EMAIL = "dono@alfa.example.com"


def token_from(mailer) -> str:
    return re.search(r"#(\S+)", mailer.sent[-1][1]).group(1)


def test_reset_changes_password_and_ends_sessions(site, mailer):
    assert site.post("/auth/forgot", json={"email": EMAIL}).status_code == 204
    token = token_from(mailer)
    new = {"token": token, "password": "outra-senha-456"}
    assert site.post("/auth/reset", json=new).status_code == 204
    assert site.get("/me").status_code == 401
    old = {"email": EMAIL, "password": "senha-de-teste-123"}
    assert site.post("/auth/login", json=old).status_code == 401
    assert site.post("/auth/login", json={**old, "password": new["password"]}).status_code == 204
    # O link só vale uma vez.
    assert site.post("/auth/reset", json=new).status_code == 422


def test_unknown_email_gets_the_same_answer(site, mailer):
    assert site.post("/auth/forgot", json={"email": "x@example.com"}).status_code == 204
    assert mailer.sent == []


def test_requests_are_limited(site, mailer):
    for _ in range(5):
        assert site.post("/auth/forgot", json={"email": EMAIL}).status_code == 204
    assert len(mailer.sent) == 3


def test_forged_token_is_refused(site):
    body = {"token": "x" * 43, "password": "outra-senha-456"}
    assert site.post("/auth/reset", json=body).status_code == 422


def test_without_smtp_the_feature_is_off(client):
    assert client.post("/auth/forgot", json={"email": EMAIL}).status_code == 503


def test_owner_edits_only_their_company(two_companies):
    alfa, beta = two_companies
    body = {
        "name": "Alfa Nova",
        "phone": "+5511911112222",
        "address": "Rua Nova, 2",
        "timezone": "America/Manaus",
    }
    assert alfa.put("/company", json=body).json()["name"] == "Alfa Nova"
    assert beta.get("/company").json()["name"] == "Beta"
    assert alfa.put("/company", json={**body, "timezone": "Lua/Base"}).status_code == 422
