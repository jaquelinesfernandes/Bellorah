"""Conversa completa pelo webhook, com a Meta substituída por um dublê."""

import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta
from itertools import count

import httpx
import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from sqlalchemy import text

from bellorah import jobs
from bellorah.config import Settings
from bellorah.main import create_app
from bellorah.messaging import outbox
from bellorah.messaging.client import MetaClient, render
from bellorah.phone import normalize_phone

from .conftest import APP_URL, registration
from .test_agenda import setup_salon

SECRET = "segredo-de-teste"
NUMBER = "100200300"
CUSTOMER = "5511988887777"
ids = count()


class FakeMeta:
    def __init__(self):
        self.requests: list[dict] = []
        self.fail = False

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.fail:
            return httpx.Response(500)
        if request.method == "POST":
            self.requests.append(json.loads(request.content))
        return httpx.Response(200, json={})


class Bot:
    def __init__(self, database):
        self.meta = FakeMeta()
        self.client_meta = MetaClient(
            "v0.0", httpx.Client(transport=httpx.MockTransport(self.meta.handler))
        )
        self.settings = Settings(
            database_url=APP_URL,
            whatsapp_app_secret=SECRET,
            whatsapp_verify_token="verifica",
            whatsapp_api_version="v0.0",
            encryption_key=Fernet.generate_key().decode(),
        )
        self.database = database
        self.queue: list[tuple[str, str]] = []
        app = create_app(self.settings, self.client_meta, lambda *a: self.queue.append(a))
        self.engine = app.state.engine
        self.http = TestClient(app, base_url="https://testserver")

    def post(self, value: dict, secret: str = SECRET):
        body = json.dumps({"entry": [{"changes": [{"value": value}]}]}).encode()
        signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return self.http.post(
            "/webhooks/whatsapp", content=body, headers={"x-hub-signature-256": signature}
        )

    def message(self, content: dict, sender: str = CUSTOMER, wamid: str | None = None):
        message = {"from": sender, "id": wamid or f"wamid.{next(ids)}"} | content
        return self.post({"metadata": {"phone_number_id": NUMBER}, "messages": [message]})

    def work(self):
        while self.queue:
            company, phone = self.queue.pop()
            jobs.handle_conversation(self.engine, self.client_meta, self.settings, company, phone)

    def send(self, content: dict, **kwargs) -> dict | None:
        """Envia como cliente e devolve a última resposta, se houver."""
        before = len(self.meta.requests)
        assert self.message(content, **kwargs).status_code == 200
        self.work()
        new = self.meta.requests[before:]
        return new[-1] if new else None

    def say(self, words: str, **kwargs):
        return self.send({"type": "text", "text": {"body": words}}, **kwargs)

    def tap(self, reply_id: str, **kwargs):
        interactive = {"type": "button_reply", "button_reply": {"id": reply_id}}
        return self.send({"type": "interactive", "interactive": interactive}, **kwargs)

    def sql(self, query: str, **params):
        with self.database.begin() as connection:
            result = connection.execute(text(query), params)
            return result.all() if result.returns_rows else []


def options(response: dict) -> list[str]:
    interactive = response["interactive"]
    if interactive["type"] == "button":
        return [b["reply"]["id"] for b in interactive["action"]["buttons"]]
    return [r["id"] for r in interactive["action"]["sections"][0]["rows"]]


def body(response: dict) -> str:
    if "text" in response:
        return response["text"]["body"]
    return response["interactive"]["body"]["text"]


@pytest.fixture
def bot(database):
    bot = Bot(database)
    with bot.http:
        assert bot.http.post("/auth/register", json=registration("Alfa")).status_code == 201
        bot.ids = setup_salon(bot.http)
        connection = {"phone_number_id": NUMBER, "access_token": "token-de-teste"}
        assert bot.http.put("/whatsapp/connection", json=connection).status_code == 204
        yield bot


def book(bot: Bot, **kwargs) -> dict:
    """Do "Agendar" até a pergunta de confirmação."""
    services = bot.tap("menu:book", **kwargs)
    days = bot.tap(f"svc:{bot.ids['service_id']}", **kwargs)
    assert options(services)[-1].startswith("svc:")
    times = bot.tap(options(days)[2], **kwargs)
    return bot.tap(options(times)[0], **kwargs)


def registered(bot: Bot, **kwargs) -> None:
    bot.say("oi", **kwargs)
    bot.say("Bia", **kwargs)


def test_cliente_novo_agenda_do_inicio_ao_fim(bot):
    assert "nome" in body(bot.say("oi"))
    assert options(bot.say("Bia")) == ["menu:book", "menu:mine", "menu:human"]

    question = book(bot)
    assert "Corte com Ana" in body(question) and "R$ 50,00" in body(question)
    assert bot.sql("select count(*) from appointments")[0][0] == 0

    assert "Agendado" in body(bot.tap(options(question)[0]))
    assert bot.sql("select count(*) from appointments")[0][0] == 1
    assert bot.meta.requests[-1]["to"] == "5511988887777"


def test_mensagem_repetida_e_botao_repetido_nao_agendam_duas_vezes(bot):
    registered(bot)
    confirm = options(book(bot))[0]
    interactive = {"type": "button_reply", "button_reply": {"id": confirm}}
    content = {"type": "interactive", "interactive": interactive}

    bot.send(content, wamid="wamid.igual")
    assert bot.send(content, wamid="wamid.igual") is None
    assert "não vale mais" in body(bot.tap(confirm))
    assert bot.sql("select count(*) from appointments")[0][0] == 1


def test_dois_clientes_no_mesmo_horario(bot):
    other = "5511977776666"
    registered(bot)
    registered(bot, sender=other)
    first = options(book(bot))[0]
    second = options(book(bot, sender=other))[0]

    assert "Agendado" in body(bot.tap(first))
    assert "não está mais disponível" in body(bot.tap(second, sender=other))
    assert bot.sql("select count(*) from appointments")[0][0] == 1


def test_cliente_nao_mexe_no_horario_de_outro(bot):
    other = "5511977776666"
    registered(bot)
    registered(bot, sender=other)
    bot.tap(options(book(bot))[0])
    appointment = bot.sql("select id from appointments")[0][0]

    for action in ("cx", "mv", "apt", "rem_ok"):
        assert "Não encontrei" in body(bot.tap(f"{action}:{appointment}", sender=other))
    assert bot.sql("select status from appointments")[0][0] == "booked"


def test_remarcar_e_cancelar_pela_conversa(bot):
    registered(bot)
    bot.tap(options(book(bot))[0])
    appointment, start = bot.sql("select id, starts_at from appointments")[0]

    days = bot.tap(f"mv:{appointment}")
    times = bot.tap(f"{options(days)[1]}")
    moved = bot.tap(options(bot.tap(options(times)[2]))[0])
    assert "Remarcado" in body(moved)
    assert bot.sql("select starts_at from appointments")[0][0] != start

    question = bot.tap(f"cx:{appointment}")
    assert "Cancelar este horário?" in body(question)
    bot.tap(options(question)[0])
    assert bot.sql("select status from appointments")[0][0] == "cancelled"


def test_atendente_e_resposta_pelo_celular_pausam_o_automatico(bot):
    registered(bot)
    bot.tap("menu:human")
    assert bot.say("quero falar do preço") is None
    assert options(bot.say("menu"))[0] == "menu:book"

    echo = {"metadata": {"phone_number_id": NUMBER}, "message_echoes": [{"to": CUSTOMER}]}
    bot.post(echo)
    assert bot.say("obrigada") is None


def test_parar_impede_avisos(bot):
    registered(bot)
    assert "não receberá" in body(bot.say("PARAR"))
    start = datetime.now(UTC) + timedelta(days=3)
    payload = bot.ids | {
        "starts_at": start.replace(hour=15, minute=0).isoformat(),
        "customer_name": "Bia",
        "customer_phone": "+" + CUSTOMER,
    }

    assert bot.http.post("/appointments", json=payload).status_code == 201
    assert bot.sql("select count(*) from outbox where dedupe_key is not null")[0][0] == 0


def test_lembrete_sai_uma_vez_e_nao_sai_se_cancelado(bot):
    registered(bot)
    bot.tap(options(book(bot))[0])
    start = bot.sql("select starts_at from appointments")[0][0]
    bot.sql("update appointments set created_at = :t", t=start - timedelta(days=3))
    soon = start - timedelta(hours=20)
    before = len(bot.meta.requests)

    for _ in range(2):
        jobs.sweep(bot.engine, bot.client_meta, bot.settings, now=soon)

    sent = bot.meta.requests[before:]
    assert [m["template"]["name"] for m in sent] == ["lembrete_agendamento"]

    bot.sql("delete from outbox")
    with bot.database.begin() as connection:
        company = connection.execute(text("select id from companies")).scalar_one()
        outbox.schedule_reminders(connection, company, soon)
    bot.sql("update appointments set status = 'cancelled'")
    jobs.sweep(bot.engine, bot.client_meta, bot.settings, now=soon)

    assert len(bot.meta.requests) == before + 1
    assert bot.sql("select status from outbox")[0][0] == "cancelled"


def test_falha_no_envio_e_tentada_de_novo(bot):
    bot.meta.fail = True
    assert bot.say("oi") is None
    assert bot.sql("select status, attempts from outbox")[0] == ("pending", 1)

    bot.meta.fail = False
    jobs.sweep(
        bot.engine, bot.client_meta, bot.settings, now=datetime.now(UTC) + timedelta(minutes=5)
    )

    assert bot.sql("select status from outbox")[0][0] == "sent"


def test_webhook_exige_assinatura_e_verificacao(bot):
    assert bot.post({}, secret="errado").status_code == 401
    assert bot.http.post("/webhooks/whatsapp", json={}).status_code == 401
    query = {"hub.mode": "subscribe", "hub.verify_token": "verifica", "hub.challenge": "123"}
    assert bot.http.get("/webhooks/whatsapp", params=query).text == "123"
    query["hub.verify_token"] = "outro"
    assert bot.http.get("/webhooks/whatsapp", params=query).status_code == 403


def test_token_cifrado_e_numero_nao_compartilhado(bot):
    assert "token-de-teste" not in bot.sql("select access_token from whatsapp_connections")[0][0]

    bot.http.cookies.clear()
    bot.http.post("/auth/register", json=registration("Beta"))
    connection = {"phone_number_id": NUMBER, "access_token": "outro-token-teste"}
    assert bot.http.put("/whatsapp/connection", json=connection).status_code == 409
    assert bot.http.get("/whatsapp/connection").json() == {"phone_number_id": None}
    bot.meta.fail = True
    connection["phone_number_id"] = "999999"
    assert bot.http.put("/whatsapp/connection", json=connection).status_code == 422


def test_textos_respeitam_os_limites_da_meta():
    message = {"type": "list", "body": "x", "button": "b" * 30, "rows": [["1", "t" * 40, ""]] * 12}

    action = render(message)["interactive"]["action"]

    assert len(action["button"]) == 20
    assert len(action["sections"][0]["rows"]) == 10
    assert len(action["sections"][0]["rows"][0]["title"]) == 24


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("551188887777", "+5511988887777"), ("+55 11 3333-4444", "+551133334444")],
)
def test_nono_digito(raw, expected):
    assert normalize_phone(raw) == expected


def test_resposta_desconhecida_nao_descarta_as_outras_mensagens(bot):
    odd = {
        "from": CUSTOMER,
        "id": "wamid.estranha",
        "type": "interactive",
        "interactive": {"type": "nfm_reply", "nfm_reply": {}},
    }
    normal = {"from": CUSTOMER, "id": "wamid.normal", "type": "text", "text": {"body": "oi"}}
    value = {"metadata": {"phone_number_id": NUMBER}, "messages": [odd, normal]}

    assert bot.post(value).status_code == 200

    assert bot.sql("select count(*) from inbound_messages")[0][0] == 2
