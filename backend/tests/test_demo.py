from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import create_engine, text

from bellorah import demo
from bellorah.accounts.service import EmailTaken
from tests.conftest import APP_URL

EMAIL, PASSWORD = "demo@studio.example.com", "senha-de-teste-123"


def test_cria_salao_de_demonstracao_uma_unica_vez(client, database):
    engine = create_engine(APP_URL)
    slug = demo.seed(engine, EMAIL, PASSWORD)

    credentials = {"email": EMAIL, "password": PASSWORD}
    assert client.post("/auth/login", json=credentials).status_code == 204
    assert len(client.get("/services").json()) == len(demo.SERVICES)
    assert len(client.get("/professionals").json()) == len(demo.TEAM)
    assert len(client.get("/waitlist").json()) == 2
    month = datetime.now(UTC).replace(day=1, hour=0, minute=0)
    period = {"start": month.isoformat(), "end": month.replace(year=month.year + 1).isoformat()}
    report = client.get("/waitlist/report", params=period).json()
    assert report["filled"] == 2 and report["recovered_cents"] > 0

    assert client.get(f"/public/{slug}").json()["services"]
    window = {"start": datetime.now(UTC), "end": datetime.now(UTC) + timedelta(days=20)}
    listed = client.get("/appointments", params={k: v.isoformat() for k, v in window.items()})
    assert {"paid", "expired"} <= {a["deposit"] for a in listed.json()}
    assert any(a["status"] == "cancelled" for a in listed.json())
    # Nada pendente: o agendador não vai consultar o Mercado Pago por causa da demonstração.
    with database.connect() as connection:
        pending = text("select count(*) from payments where status = 'pending'")
        assert connection.execute(pending).scalar_one() == 0

    professional = {**credentials, "email": demo.professional_email(EMAIL)}
    assert client.post("/auth/login", json=professional).status_code == 204
    assert client.get("/me").json()["role"] == "professional"

    with pytest.raises(EmailTaken):
        demo.seed(engine, EMAIL, PASSWORD)
    engine.dispose()
