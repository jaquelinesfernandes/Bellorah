"""Confirmação obrigatória antes de mudar a agenda (RF33).

O assistente só chama `propose`. `confirm` é chamado pelo tratamento do botão tocado
pelo cliente, nunca pelo modelo.
"""

from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID, uuid4

from sqlalchemy import Connection, text

PROPOSAL_TTL = timedelta(minutes=15)


class Action(StrEnum):
    BOOK = "book"
    RESCHEDULE = "reschedule"
    CANCEL = "cancel"


@dataclass(frozen=True)
class Change:
    """O que será gravado. O resumo mostrado ao cliente deve sair destes campos."""

    action: Action
    service_id: UUID | None = None
    professional_id: UUID | None = None
    start: datetime | None = None
    appointment_id: UUID | None = None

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


def propose(
    connection: Connection, company_id: UUID, phone: str, change: Change, now: datetime
) -> Proposal:
    """Uma proposta pendente por cliente: a nova substitui a anterior."""
    proposal = Proposal(id=uuid4().hex, change=change, expires_at=now + PROPOSAL_TTL)
    discard(connection, phone)
    connection.execute(
        text("""
            insert into pending_proposals (company_id, phone, id, action, service_id,
                professional_id, starts_at, appointment_id, expires_at)
            values (:company, :phone, :id, :action, :service_id, :professional_id, :start,
                :appointment_id, :expires)
        """),
        {
            **asdict(change),
            "company": company_id,
            "phone": phone,
            "id": proposal.id,
            "expires": proposal.expires_at,
        },
    )
    return proposal


def confirm(connection: Connection, phone: str, proposal_id: str, now: datetime) -> Change:
    """Consome a proposta e devolve a mudança. Cada proposta só vale uma vez."""
    row = connection.execute(
        text("delete from pending_proposals where phone = :phone and id = :id returning *"),
        {"phone": phone, "id": proposal_id},
    ).one_or_none()
    if row is None or now >= row.expires_at:
        raise ProposalUnavailable
    return Change(
        Action(row.action),
        service_id=row.service_id,
        professional_id=row.professional_id,
        start=row.starts_at,
        appointment_id=row.appointment_id,
    )


def discard(connection: Connection, phone: str) -> None:
    connection.execute(text("delete from pending_proposals where phone = :phone"), {"phone": phone})
