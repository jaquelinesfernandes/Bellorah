"""Critério de aceite: uma empresa não lê nem altera dados de outra."""

from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from bellorah.db import tenant

from .conftest import APP_URL


@pytest.fixture
def app_engine():
    engine = create_engine(APP_URL)
    yield engine
    engine.dispose()


def test_cada_dono_ve_somente_a_propria_empresa(two_companies):
    alfa, beta = two_companies

    assert alfa.get("/company").json()["name"] == "Alfa"
    assert beta.get("/company").json()["name"] == "Beta"


def test_trocar_o_identificador_na_requisicao_nao_da_acesso(two_companies):
    alfa, beta = two_companies
    beta_user = beta.get("/me").json()["id"]

    assert beta.get(f"/users/{beta_user}").status_code == 200
    assert alfa.get(f"/users/{beta_user}").status_code == 404


def test_profissional_nao_usa_rota_do_dono(two_companies, database):
    alfa, _ = two_companies
    user_id = alfa.get("/me").json()["id"]
    with database.begin() as connection:
        connection.execute(
            text("update users set role = 'professional' where id = :id"), {"id": user_id}
        )

    assert alfa.get(f"/users/{user_id}").status_code == 403


@pytest.mark.parametrize("table", ["companies", "users", "sessions"])
def test_sem_empresa_definida_nada_aparece(two_companies, app_engine, table):
    with app_engine.connect() as connection:
        assert connection.execute(text(f"select count(*) from {table}")).scalar_one() == 0


@pytest.mark.parametrize("table", ["companies", "users", "sessions"])
def test_consulta_sem_filtro_so_traz_a_propria_empresa(two_companies, app_engine, table):
    alfa, _ = two_companies
    company_id = alfa.get("/company").json()["id"]

    with tenant(app_engine, company_id) as connection:
        assert connection.execute(text(f"select count(*) from {table}")).scalar_one() == 1


def test_banco_recusa_alterar_ou_inserir_em_outra_empresa(two_companies, app_engine):
    alfa, beta = two_companies
    alfa_id = alfa.get("/company").json()["id"]
    beta_id = beta.get("/company").json()["id"]

    with tenant(app_engine, alfa_id) as connection:
        updated = connection.execute(
            text("update companies set name = 'x' where id = :id"), {"id": beta_id}
        )
        assert updated.rowcount == 0

    with pytest.raises(DBAPIError, match="row-level security"), tenant(app_engine, alfa_id) as c:
        c.execute(
            text("""
                insert into users (company_id, email, password_hash, role)
                values (:company, 'x@example.com', 'x', 'owner')
            """),
            {"company": beta_id},
        )
    assert beta.get("/company").json()["name"] == "Beta"


def test_empresa_nao_vaza_para_a_proxima_transacao(two_companies, app_engine):
    with tenant(app_engine, uuid4()):
        pass
    alfa, _ = two_companies
    with tenant(app_engine, alfa.get("/company").json()["id"]):
        pass

    with app_engine.connect() as connection:
        assert connection.execute(text("select count(*) from companies")).scalar_one() == 0
