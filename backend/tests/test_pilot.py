"""Presença confirmada, exclusão de dados e limite por IP."""

from datetime import UTC, datetime, timedelta
from itertools import count

from fastapi.testclient import TestClient

from bellorah.config import Settings
from bellorah.main import create_app

from .conftest import APP_URL, registration
from .test_agenda import setup_salon
from .test_whatsapp import body, book, bot, options, registered  # noqa: F401, F811

PHONE = "+5511988887777"


def upcoming(bot) -> list[dict]:
    now = datetime.now(UTC)
    window = {"start": now.isoformat(), "end": (now + timedelta(days=60)).isoformat()}
    return bot.http.get("/appointments", params=window).json()


def test_reminder_answer_is_recorded_and_dropped_on_reschedule(bot):
    registered(bot)
    bot.tap(options(book(bot))[0])
    (appointment,) = upcoming(bot)
    assert appointment["confirmed"] is False

    assert "confirmada" in body(bot.tap(f"rem_ok:{appointment['id']}"))
    assert upcoming(bot)[0]["confirmed"] is True

    days = bot.tap(f"mv:{appointment['id']}")
    times = bot.tap(options(days)[1])
    bot.tap(options(bot.tap(options(times)[1]))[0])
    assert upcoming(bot)[0]["confirmed"] is False


def test_erasing_removes_identity_and_cancels_the_future(bot):
    registered(bot)
    bot.tap(options(book(bot))[0])

    done = bot.http.post("/customers/erase", json={"phone": "(11) 98888-7777"})

    assert done.json() == {"found": True, "cancelled": 1}
    (kept,) = upcoming(bot)
    assert (kept["customer_name"], kept["status"]) == ("Cliente removida", "cancelled")
    for table in ("conversations", "inbound_messages", "outbox"):
        assert bot.sql(f"select count(*) from {table}")[0][0] == 0
    assert bot.sql("select count(*) from customers where phone = :p", p=PHONE)[0][0] == 0
    again = bot.http.post("/customers/erase", json={"phone": PHONE})
    assert again.json() == {"found": False, "cancelled": 0}


def test_erasing_stays_inside_the_company(two_companies):
    alfa, beta = two_companies
    ids = setup_salon(alfa)
    start = (datetime.now(UTC) + timedelta(days=3)).replace(hour=15, minute=0, second=0)
    data = ids | {"starts_at": start.isoformat(), "customer_name": "Bia", "customer_phone": PHONE}
    assert alfa.post("/appointments", json=data).status_code == 201

    assert beta.post("/customers/erase", json={"phone": PHONE}).json()["found"] is False
    assert alfa.post("/customers/erase", json={"phone": PHONE}).json()["cancelled"] == 1


def site(behind_proxy: bool) -> TestClient:
    settings = Settings(database_url=APP_URL, client_ip_behind_proxy=behind_proxy)
    return TestClient(create_app(settings), base_url="https://testserver")


emails = count()


def login(client, forwarded: str) -> int:
    # Um e-mail novo a cada vez, para não bater no limite por e-mail.
    body = {"email": f"p{next(emails)}@example.com", "password": "errada-errada"}
    return client.post("/auth/login", json=body, headers={"x-forwarded-for": forwarded}).status_code


def test_limit_uses_only_the_address_added_by_the_proxy(database):
    with site(behind_proxy=True) as client:
        for number in range(30):
            # Quem ataca troca o começo do cabeçalho; o proxy escreve o fim.
            assert login(client, f"1.1.1.{number}, 9.9.9.9") != 429
        assert login(client, "7.7.7.7, 9.9.9.9") == 429
        assert login(client, "8.8.8.8") != 429
        assert client.post("/auth/register", json=registration("Alfa")).status_code == 201


def test_without_the_proxy_there_is_no_ip_limit(database):
    with site(behind_proxy=False) as client:
        for _ in range(40):
            assert login(client, "9.9.9.9") != 429
