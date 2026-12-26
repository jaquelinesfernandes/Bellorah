import pytest
from sqlalchemy import create_engine, text

from bellorah.config import Settings
from bellorah.main import create_app

from .conftest import OWNER_URL, registration


def credentials(name="Alfa", password="senha-de-teste-123"):
    return {"email": f"dono@{name.lower()}.example.com", "password": password}


def test_cadastro_cria_empresa_e_ja_entra(client):
    response = client.post("/auth/register", json=registration("Alfa"))

    cookie = response.headers["set-cookie"]
    assert response.status_code == 201
    assert all(flag in cookie for flag in ("HttpOnly", "Secure", "SameSite=lax"))
    assert client.get("/me").json()["role"] == "owner"
    assert client.get("/company").json()["timezone"] == "America/Sao_Paulo"


def test_email_repetido_e_recusado_sem_deixar_empresa_orfa(client, database):
    client.post("/auth/register", json=registration("Alfa"))
    repeated = registration("Alfa") | {"email": "DONO@alfa.example.com"}

    assert client.post("/auth/register", json=repeated).status_code == 409
    with database.connect() as connection:
        assert connection.execute(text("select count(*) from companies")).scalar_one() == 1


@pytest.mark.parametrize(
    "change", [{"password": "curta"}, {"timezone": "Marte/Base"}, {"phone": "abc"}]
)
def test_cadastro_invalido(client, change):
    assert client.post("/auth/register", json=registration("Alfa") | change).status_code == 422


def test_senha_e_token_nao_sao_guardados_em_texto(client, database):
    client.post("/auth/register", json=registration("Alfa"))
    token = client.cookies["bellorah_session"]

    with database.connect() as connection:
        password_hash = connection.execute(text("select password_hash from users")).scalar_one()
        token_hash = connection.execute(text("select token_hash from sessions")).scalar_one()
    assert password_hash.startswith("$argon2id$")
    assert token.encode() != bytes(token_hash)


def test_login_e_logout(client, new_client):
    client.post("/auth/register", json=registration("Alfa"))
    other = new_client()

    assert other.post("/auth/login", json=credentials()).status_code == 204
    token = other.cookies["bellorah_session"]
    assert other.post("/auth/logout").status_code == 204

    # Reapresentar o token antigo não funciona: a sessão foi apagada no banco.
    other.cookies.set("bellorah_session", token)
    assert other.get("/me").status_code == 401
    assert client.get("/me").status_code == 200


def test_senha_errada_e_email_inexistente_dao_a_mesma_resposta(client):
    client.post("/auth/register", json=registration("Alfa"))

    wrong = client.post("/auth/login", json=credentials(password="errada"))
    unknown = client.post("/auth/login", json=credentials(name="Nada"))

    assert (wrong.status_code, wrong.json()) == (unknown.status_code, unknown.json())
    assert wrong.status_code == 401


def test_bloqueia_apos_5_falhas(client):
    client.post("/auth/register", json=registration("Alfa"))

    codes = [
        client.post("/auth/login", json=credentials(password="errada")).status_code
        for _ in range(5)
    ]

    assert codes == [401] * 5
    assert client.post("/auth/login", json=credentials()).status_code == 429


def test_sessao_vencida_nao_entra(client, database):
    client.post("/auth/register", json=registration("Alfa"))
    with database.begin() as connection:
        connection.execute(text("update sessions set expires_at = now() - interval '1 second'"))

    assert client.get("/me").status_code == 401


def test_sem_cookie_nao_entra(client):
    assert client.get("/company").status_code == 401


def test_aplicacao_nao_sobe_com_papel_que_ignora_rls(database):
    from fastapi.testclient import TestClient

    app = create_app(Settings(database_url=OWNER_URL))

    with pytest.raises(RuntimeError, match="Row Level Security"), TestClient(app):
        pass
    create_engine(OWNER_URL).dispose()
