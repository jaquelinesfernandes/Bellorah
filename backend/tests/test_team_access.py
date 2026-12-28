"""Login do profissional (RF04): convite, o que enxerga e o que não pode."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from bellorah.config import Settings
from bellorah.main import create_app

from .conftest import APP_URL, registration
from .test_password import FakeMailer

SECRET = "senha-do-profissional"
EMAIL = "ana@example.com"


@pytest.fixture
def mailer():
    return FakeMailer()


@pytest.fixture
def app(database, mailer):
    return create_app(Settings(database_url=APP_URL, cookie_secure=True), mailer=mailer)


@pytest.fixture
def salon(app, new_client, database):
    """Dono, duas pessoas na equipe e um horário já começado para cada uma."""
    owner = new_client()
    assert owner.post("/auth/register", json=registration("Alfa")).status_code == 201
    service = owner.post(
        "/services", json={"name": "Corte", "duration_minutes": 60, "price_cents": 8000}
    ).json()["id"]
    team = {}
    for name in ("Ana", "Bia"):
        team[name] = owner.post("/professionals", json={"name": name}).json()["id"]
        owner.put(f"/professionals/{team[name]}/services", json=[service])
    with database.begin() as connection:
        customer = connection.execute(
            text("""
                insert into customers (company_id, name, phone)
                select id, 'Carla', '+5511988887777' from companies returning id
            """)
        ).scalar_one()
        appointments = {
            name: str(
                connection.execute(
                    text("""
                        insert into appointments (company_id, professional_id, service_id,
                            customer_id, starts_at, ends_at, price_cents)
                        select id, :professional, :service, :customer,
                            now() - interval '2 hours', now() - interval '1 hour', 8000
                        from companies returning id
                    """),
                    {"professional": professional, "service": service, "customer": customer},
                ).scalar_one()
            )
            for name, professional in team.items()
        }
    return owner, team, appointments


def invite(owner, professional: str, email: str = EMAIL):
    return owner.post(f"/professionals/{professional}/access", json={"email": email})


def accept(app, mailer) -> TestClient:
    """Abre o link do convite, cria a senha e entra."""
    client = TestClient(app, base_url="https://testserver")
    token = re.search(r"#(\S+)", mailer.sent[-1][1]).group(1)
    assert client.post("/auth/reset", json={"token": token, "password": SECRET}).status_code == 204
    login = {"email": EMAIL, "password": SECRET}
    assert client.post("/auth/login", json=login).status_code == 204
    return client


def period() -> dict[str, str]:
    now = datetime.now(UTC)
    return {
        "start": (now - timedelta(days=1)).isoformat(),
        "end": (now + timedelta(days=1)).isoformat(),
    }


def test_professional_sees_only_the_own_agenda_without_phones(app, salon, mailer):
    owner, team, appointments = salon
    assert invite(owner, team["Ana"]).status_code == 204
    ana = accept(app, mailer)

    assert ana.get("/me").json()["professional_id"] == team["Ana"]
    for extra in ({}, {"professional_id": team["Bia"]}):
        listed = ana.get("/appointments", params={**period(), **extra}).json()
        assert [a["id"] for a in listed] == [appointments["Ana"]]
        assert listed[0]["customer_phone"] == ""
    assert len(owner.get("/appointments", params=period()).json()) == 2


def test_professional_marks_only_the_own_appointment(app, salon, mailer):
    owner, team, appointments = salon
    invite(owner, team["Ana"])
    ana = accept(app, mailer)
    done = {"status": "done"}

    other = ana.post(f"/appointments/{appointments['Bia']}/status", json=done)
    assert other.status_code == 404
    own = ana.post(f"/appointments/{appointments['Ana']}/status", json=done)
    assert own.status_code == 200
    assert own.json()["customer_phone"] == ""


def test_professional_cannot_manage_the_salon(app, salon, mailer):
    owner, team, appointments = salon
    invite(owner, team["Ana"])
    ana = accept(app, mailer)

    assert ana.post(f"/appointments/{appointments['Ana']}/cancel").status_code == 403
    assert ana.get("/waitlist").status_code == 403
    assert ana.post("/customers/erase", json={"phone": "11988887777"}).status_code == 403
    assert ana.get("/reports/month", params={"month": "2026-12"}).status_code == 403
    assert invite(ana, team["Bia"], "bia@example.com").status_code == 403
    assert ana.get(f"/professionals/{team['Bia']}/time-off").status_code == 403
    assert ana.get(f"/professionals/{team['Bia']}/working-hours").status_code == 403
    assert ana.get(f"/professionals/{team['Ana']}/working-hours").status_code == 200


def test_removing_access_or_deactivating_ends_the_session(app, salon, mailer):
    owner, team, _ = salon
    invite(owner, team["Ana"])
    ana = accept(app, mailer)
    path = f"/professionals/{team['Ana']}"

    owner.put(path, json={"name": "Ana", "active": False})
    assert ana.get("/me").status_code == 401
    login = {"email": EMAIL, "password": SECRET}
    assert ana.post("/auth/login", json=login).status_code == 401
    assert invite(owner, team["Ana"]).status_code == 409

    owner.put(path, json={"name": "Ana", "active": True})
    assert owner.get(f"{path}/access").json() == {"email": EMAIL}
    assert owner.delete(f"{path}/access").status_code == 204
    assert ana.get("/me").status_code == 401
    assert ana.post("/auth/login", json=login).status_code == 401
    assert owner.get(f"{path}/access").json() == {"email": None}


def test_invite_refuses_a_taken_email_and_limits_resends(salon, mailer):
    owner, team, _ = salon
    assert invite(owner, team["Ana"], "dono@alfa.example.com").status_code == 409
    for _attempt in range(3):
        assert invite(owner, team["Ana"]).status_code == 204
    assert invite(owner, team["Ana"]).status_code == 429
    assert invite(owner, team["Ana"], "outra@example.com").status_code == 409
    assert invite(owner, team["Bia"]).status_code == 409


def test_another_company_cannot_reach_the_access(salon, new_client):
    owner, team, _ = salon
    invite(owner, team["Ana"])
    other = new_client()
    assert other.post("/auth/register", json=registration("Beta")).status_code == 201
    path = f"/professionals/{team['Ana']}/access"

    assert other.get(path).status_code == 404
    assert other.delete(path).status_code == 404
    assert invite(other, team["Ana"], "x@example.com").status_code == 404
    assert owner.get(path).json() == {"email": EMAIL}
