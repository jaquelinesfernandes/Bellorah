from datetime import UTC, datetime

import pytest
from sqlalchemy import create_engine

from bellorah import demo
from bellorah.accounts.service import EmailTaken
from tests.conftest import APP_URL

EMAIL, PASSWORD = "demo@studio.example.com", "senha-de-teste-123"


def test_cria_salao_de_demonstracao_uma_unica_vez(client, database):
    engine = create_engine(APP_URL)
    demo.seed(engine, EMAIL, PASSWORD)

    credentials = {"email": EMAIL, "password": PASSWORD}
    assert client.post("/auth/login", json=credentials).status_code == 204
    assert len(client.get("/services").json()) == len(demo.SERVICES)
    assert len(client.get("/professionals").json()) == len(demo.TEAM)
    assert len(client.get("/waitlist").json()) == 2
    month = datetime.now(UTC).replace(day=1, hour=0, minute=0)
    period = {"start": month.isoformat(), "end": month.replace(year=month.year + 1).isoformat()}
    report = client.get("/waitlist/report", params=period).json()
    assert report["filled"] == 2 and report["recovered_cents"] > 0

    with pytest.raises(EmailTaken):
        demo.seed(engine, EMAIL, PASSWORD)
    engine.dispose()
