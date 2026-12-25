"""Confirmação obrigatória antes de mudar a agenda (RF33).

O assistente só chama `propose`. `confirm` é chamado pelo tratamento do botão tocado
pelo cliente, nunca pelo modelo.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import uuid4

PROPOSAL_TTL = timedelta(minutes=15)


class Action(StrEnum):
    BOOK = "book"
    RESCHEDULE = "reschedule"
    CANCEL = "cancel"


@dataclass(frozen=True)
class Change:
    """O que será gravado. O resumo mostrado ao cliente deve sair destes campos."""

    action: Action
    service_id: str | None = None
    professional_id: str | None = None
    start: datetime | None = None
    appointment_id: str | None = None

    def __post_init__(self) -> None:
        if self.start is not None and self.start.utcoffset() is None:
            raise ValueError("start precisa ter fuso")
        if self.action is not Action.BOOK and not self.appointment_id:
            raise ValueError("appointment_id é obrigatório para remarcar ou cancelar")
        if self.action is not Action.CANCEL and self.start is None:
            raise ValueError("start é obrigatório para agendar ou remarcar")
        if self.action is Action.BOOK and not (self.service_id and self.professional_id):
            raise ValueError("serviço e profissional são obrigatórios para agendar")


@dataclass(frozen=True)
class Proposal:
    id: str
    change: Change
    expires_at: datetime


class ProposalUnavailable(Exception):
    """Não há proposta válida: inexistente, substituída, já usada ou vencida."""


class ConfirmationGate:
    """Uma proposta pendente por empresa e cliente.

    Guarda em memória enquanto o local do estado da conversa não é decidido.
    """

    def __init__(self) -> None:
        self._pending: dict[tuple[str, str], Proposal] = {}

    def propose(self, company_id: str, phone: str, change: Change, now: datetime) -> Proposal:
        proposal = Proposal(id=uuid4().hex, change=change, expires_at=now + PROPOSAL_TTL)
        self._pending[(company_id, phone)] = proposal
        return proposal

    def confirm(self, company_id: str, phone: str, proposal_id: str, now: datetime) -> Change:
        """Consome a proposta e devolve a mudança. Cada proposta só vale uma vez."""
        key = (company_id, phone)
        proposal = self._pending.get(key)
        if proposal is None or proposal.id != proposal_id:
            raise ProposalUnavailable
        del self._pending[key]
        if now >= proposal.expires_at:
            raise ProposalUnavailable
        return proposal.change

    def discard(self, company_id: str, phone: str) -> None:
        self._pending.pop((company_id, phone), None)
