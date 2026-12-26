from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine

from bellorah.conversation import confirmation
from bellorah.conversation.confirmation import Action, Change, ProposalUnavailable
from bellorah.db import tenant

from .conftest import APP_URL

NOW = datetime(2027, 1, 4, 12, 0, tzinfo=UTC)
BOOK = Change(
    Action.BOOK, service_id=uuid4(), professional_id=uuid4(), start=NOW + timedelta(days=1)
)


@pytest.fixture
def db(two_companies):
    engine = create_engine(APP_URL)
    with tenant(engine, two_companies[0].get("/company").json()["id"]) as connection:
        yield connection, two_companies[0].get("/company").json()["id"]
    engine.dispose()


def test_confirmacao_devolve_a_mudanca_uma_unica_vez(db):
    connection, company = db
    proposal = confirmation.propose(connection, company, "+5511", BOOK, NOW)

    assert confirmation.confirm(connection, "+5511", proposal.id, NOW) == BOOK
    with pytest.raises(ProposalUnavailable):
        confirmation.confirm(connection, "+5511", proposal.id, NOW)


def test_botao_antigo_nao_confirma_proposta_nova(db):
    connection, company = db
    old = confirmation.propose(connection, company, "+5511", BOOK, NOW)
    new = confirmation.propose(connection, company, "+5511", BOOK, NOW)

    with pytest.raises(ProposalUnavailable):
        confirmation.confirm(connection, "+5511", old.id, NOW)
    assert confirmation.confirm(connection, "+5511", new.id, NOW) == BOOK


def test_vencida_ou_de_outro_cliente_nao_confirma(db):
    connection, company = db
    proposal = confirmation.propose(connection, company, "+5511", BOOK, NOW)

    with pytest.raises(ProposalUnavailable):
        confirmation.confirm(connection, "+5522", proposal.id, NOW)
    with pytest.raises(ProposalUnavailable):
        confirmation.confirm(connection, "+5511", proposal.id, NOW + timedelta(minutes=15))


@pytest.mark.parametrize(
    "fields",
    [
        {"action": Action.CANCEL},
        {"action": Action.RESCHEDULE, "appointment_id": uuid4()},
        {"action": Action.BOOK, "start": NOW},
        {
            "action": Action.BOOK,
            "service_id": uuid4(),
            "professional_id": uuid4(),
            "start": NOW.replace(tzinfo=None),
        },
    ],
)
def test_mudanca_incompleta_ou_sem_fuso_e_recusada(fields):
    with pytest.raises(ValueError):
        Change(**fields)
