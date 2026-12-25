from datetime import UTC, datetime, timedelta

import pytest

from bellorah.confirmation import Action, Change, ConfirmationGate, ProposalUnavailable

NOW = datetime(2027, 1, 4, 12, 0, tzinfo=UTC)
BOOK = Change(Action.BOOK, service_id="corte", professional_id="ana", start=NOW + timedelta(days=1))


def test_confirmacao_devolve_a_mudanca_uma_unica_vez():
    gate = ConfirmationGate()
    proposal = gate.propose("salao", "5511", BOOK, NOW)

    assert gate.confirm("salao", "5511", proposal.id, NOW) == BOOK
    with pytest.raises(ProposalUnavailable):
        gate.confirm("salao", "5511", proposal.id, NOW)


def test_botao_antigo_nao_confirma_proposta_nova():
    gate = ConfirmationGate()
    old = gate.propose("salao", "5511", BOOK, NOW)
    new = gate.propose("salao", "5511", BOOK, NOW)

    with pytest.raises(ProposalUnavailable):
        gate.confirm("salao", "5511", old.id, NOW)
    assert gate.confirm("salao", "5511", new.id, NOW) == BOOK


def test_proposta_vence_em_15_minutos():
    gate = ConfirmationGate()
    proposal = gate.propose("salao", "5511", BOOK, NOW)

    with pytest.raises(ProposalUnavailable):
        gate.confirm("salao", "5511", proposal.id, NOW + timedelta(minutes=15))


@pytest.mark.parametrize(("company", "phone"), [("outro", "5511"), ("salao", "5522")])
def test_outra_empresa_ou_cliente_nao_confirma(company, phone):
    gate = ConfirmationGate()
    proposal = gate.propose("salao", "5511", BOOK, NOW)

    with pytest.raises(ProposalUnavailable):
        gate.confirm(company, phone, proposal.id, NOW)


def test_proposta_descartada_nao_confirma():
    gate = ConfirmationGate()
    proposal = gate.propose("salao", "5511", BOOK, NOW)
    gate.discard("salao", "5511")

    with pytest.raises(ProposalUnavailable):
        gate.confirm("salao", "5511", proposal.id, NOW)


@pytest.mark.parametrize(
    "fields",
    [
        {"action": Action.CANCEL},
        {"action": Action.RESCHEDULE, "appointment_id": "1"},
        {"action": Action.BOOK, "start": NOW},
        {
            "action": Action.BOOK,
            "service_id": "c",
            "professional_id": "a",
            "start": NOW.replace(tzinfo=None),
        },
    ],
)
def test_mudanca_incompleta_ou_sem_fuso_e_recusada(fields):
    with pytest.raises(ValueError):
        Change(**fields)
