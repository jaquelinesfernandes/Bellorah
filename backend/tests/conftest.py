import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from bellorah.config import Settings
from bellorah.main import create_app

# Os testes não leem o backend/.env: chaves locais não podem mudar o resultado.
Settings.model_config["env_file"] = None

# Banco local do docker-compose; o CI pode trocar pelas variáveis de ambiente.
APP_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg://bellorah_app:bellorah_app_dev@127.0.0.1:55432/bellorah_test",
)
OWNER_URL = os.getenv(
    "TEST_MIGRATION_DATABASE_URL",
    "postgresql+psycopg://bellorah_owner:bellorah_dev@127.0.0.1:55432/bellorah_test",
)


@pytest.fixture(scope="session")
def owner_engine():
    root = Path(__file__).parents[1]
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "migrations"))
    config.set_main_option("sqlalchemy.url", OWNER_URL)
    # Ida e volta: garante que a migração é reversível.
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = create_engine(OWNER_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def database(owner_engine):
    with owner_engine.begin() as connection:
        connection.execute(text("truncate companies, login_failures, rate_hits cascade"))
    return owner_engine


@pytest.fixture
def app(database):
    return create_app(Settings(database_url=APP_URL, cookie_secure=True))


@pytest.fixture
def new_client(app):
    clients = []

    def factory() -> TestClient:
        client = TestClient(app, base_url="https://testserver")
        client.__enter__()
        clients.append(client)
        return client

    yield factory
    for client in clients:
        client.__exit__(None, None, None)


@pytest.fixture
def client(new_client):
    return new_client()


def registration(name: str) -> dict[str, str]:
    return {
        "company_name": name,
        "phone": "+5511999990000",
        "address": "Rua Teste, 1",
        "email": f"dono@{name.lower()}.example.com",
        "password": "senha-de-teste-123",
    }


@pytest.fixture
def two_companies(new_client):
    """Dois clientes HTTP, cada um autenticado como dono de uma empresa."""
    pair = []
    for name in ("Alfa", "Beta"):
        client = new_client()
        assert client.post("/auth/register", json=registration(name)).status_code == 201
        pair.append(client)
    return pair
