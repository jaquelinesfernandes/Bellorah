"""Sinal por Pix, com o Mercado Pago substituído por um dublê."""

import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from bellorah import jobs
from bellorah.config import Settings
from bellorah.main import create_app
from bellorah.messaging.client import MetaClient
from bellorah.payments.mercadopago import MercadoPago
from bellorah.payments.service import Payments

from .conftest import APP_URL, registration
from .test_agenda import setup_salon
from .test_booking import open_day, request
from .test_whatsapp import NUMBER, Bot, options, registered
from .test_whatsapp import book as book_chat


class FakeMercadoPago:
    def __init__(self):
        self.created: list[dict] = []
        self.status = "pending"
        self.down = False

    def handler(self, call: httpx.Request) -> httpx.Response:
        if self.down:
            return httpx.Response(500)
        if call.method == "POST":
            self.created.append(json.loads(call.content))
            data = {"transaction_data": {"qr_code": "000201-copia-e-cola"}}
            return httpx.Response(201, json={"id": 42, "point_of_interaction": data})
        return httpx.Response(200, json={"status": self.status})


@pytest.fixture
def shop(database):
    fake = FakeMercadoPago()
    settings = Settings(database_url=APP_URL, encryption_key=Fernet.generate_key().decode())
    gateway = MercadoPago(httpx.Client(transport=httpx.MockTransport(fake.handler)))
    payments = Payments(settings, gateway)
    app = create_app(settings, payments=payments)
    with TestClient(app, base_url="https://testserver") as owner:
        assert owner.post("/auth/register", json=registration("Alfa")).status_code == 201
        setup_salon(owner)
        owner.put("/booking-link", json={"slug": "alfa"})
        body = {"deposit_percent": 30, "access_token": "TEST-token-do-salao"}
        assert owner.put("/payments/settings", json=body).status_code == 200
        visitor = TestClient(app, base_url="https://testserver")
        service = visitor.get("/public/alfa").json()["services"][0]["id"]
        day, times = open_day(visitor, "alfa", service)

        def book():
            return visitor.post("/public/alfa/appointments", json=request(service, times[0]))

        def sweep(minutes=0):
            meta = MetaClient("v0.0")
            now = datetime.now(UTC) + timedelta(minutes=minutes)
            jobs.sweep(app.state.engine, meta, settings, now=now, payments=payments)

        def appointment():
            window = {"start": f"{day}T00:00:00-03:00", "end": f"{day}T23:59:00-03:00"}
            (found,) = owner.get("/appointments", params=window).json()
            return found

        yield owner, visitor, fake, book, sweep, appointment


def test_booking_asks_for_the_deposit_and_payment_confirms_it(shop):
    owner, visitor, fake, book, sweep, appointment = shop

    deposit = book().json()["deposit"]

    assert deposit["qr_code"] == "000201-copia-e-cola"
    assert deposit["amount_cents"] == 1500
    assert fake.created[0]["transaction_amount"] == 15.0
    assert appointment()["deposit"] == "pending"
    fake.status = "approved"
    sweep()
    assert appointment()["deposit"] == "paid"
    url = f"/public/alfa/payments/{deposit['id']}"
    assert visitor.get(url).json() == {"status": "paid"}


def test_unpaid_deposit_frees_the_slot_only_after_the_deadline(shop):
    _, _, fake, book, sweep, appointment = shop
    book()
    sweep(minutes=20)
    assert appointment()["status"] == "booked"
    # Sem resposta do Mercado Pago não se cancela: pode ter sido pago.
    fake.down = True
    sweep(minutes=40)
    assert appointment()["status"] == "booked"
    fake.down = False
    sweep(minutes=40)
    assert (appointment()["status"], appointment()["deposit"]) == ("cancelled", "expired")


def test_pix_failure_books_nothing(shop):
    owner, _, fake, book, _, _ = shop
    fake.down = True
    assert book().status_code == 502
    now = datetime.now(UTC)
    window = {"start": now.isoformat(), "end": (now + timedelta(days=40)).isoformat()}
    assert owner.get("/appointments", params=window).json() == []


def test_token_is_never_returned_and_zero_percent_turns_it_off(shop):
    owner, _, fake, book, _, _ = shop
    assert "TEST-token" not in owner.get("/payments/settings").text
    owner.put("/payments/settings", json={"deposit_percent": 0})
    assert book().json()["deposit"] is None
    assert fake.created == []


def test_conversation_sends_the_pix_code_after_confirmation(database, monkeypatch):
    fake = FakeMercadoPago()
    bot = Bot(database)
    gateway = MercadoPago(httpx.Client(transport=httpx.MockTransport(fake.handler)))
    payments = Payments(bot.settings, gateway)

    def work():
        while bot.queue:
            company, phone = bot.queue.pop()
            jobs.handle_conversation(
                bot.engine, bot.client_meta, bot.settings, company, phone, payments=payments
            )

    monkeypatch.setattr(bot, "work", work)
    with bot.http:
        assert bot.http.post("/auth/register", json=registration("Alfa")).status_code == 201
        bot.ids = setup_salon(bot.http)
        number = {"phone_number_id": NUMBER, "access_token": "token-de-teste"}
        assert bot.http.put("/whatsapp/connection", json=number).status_code == 204
        bot.sql(
            "insert into payment_accounts select id, :token, 50 from companies",
            token=payments.encrypt("TEST-token"),
        )
        registered(bot)
        confirm = options(book_chat(bot))[0]
        sent = len(bot.meta.requests)
        bot.tap(confirm)

    first, second = bot.meta.requests[sent:]
    assert "R$ 25,00" in first["text"]["body"]
    assert second["text"]["body"] == "000201-copia-e-cola"
