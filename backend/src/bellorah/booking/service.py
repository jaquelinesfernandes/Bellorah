"""Agendamento pelo link público do salão.

Quem usa não tem login: nada daqui devolve dados de clientes, e há limites por telefone e
por salão contra agendamentos falsos.
"""

from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from sqlalchemy import Connection, text

from bellorah.conversation.flow import HORIZON, MIN_NOTICE
from bellorah.scheduling import schemas
from bellorah.scheduling import service as agenda

MAX_OPEN_PER_PHONE = 3
MAX_PER_HOUR = 30  # por salão


class LimitReached(Exception):
    pass


def professionals(connection: Connection, service_id: UUID) -> list[UUID]:
    return list(
        connection.execute(
            text("""
                select p.id from professional_services ps
                join professionals p on p.id = ps.professional_id and p.active
                join services s on s.id = ps.service_id and s.active
                where ps.service_id = :service order by p.id
            """),
            {"service": service_id},
        ).scalars()
    )


def slots(
    connection: Connection,
    service_id: UUID,
    professional_id: UUID | None,
    day: date,
    now: datetime,
) -> dict[datetime, UUID]:
    """Horário livre -> profissional que o atende."""
    everyone = professionals(connection, service_id)
    wanted = everyone if professional_id is None else [p for p in everyone if p == professional_id]
    found: dict[datetime, UUID] = {}
    if not now.date() - timedelta(days=1) <= day <= (now + HORIZON).date() + timedelta(days=1):
        return found
    for professional in wanted:
        for start in agenda.free_slots(
            connection, professional, service_id, day, not_before=now + MIN_NOTICE
        ):
            if start <= now + HORIZON:
                found.setdefault(start, professional)
    return dict(sorted(found.items()))


def _check_limits(connection: Connection, phone: str, now: datetime) -> None:
    # Serializa os pedidos do mesmo salão, para os limites valerem em paralelo.
    connection.execute(text("select 1 from companies for update"))
    open_count = connection.execute(
        text("""
            select count(*) from appointments a join customers c on c.id = a.customer_id
            where c.phone = :phone and a.status = 'booked' and a.starts_at > :now
        """),
        {"phone": phone, "now": now},
    ).scalar_one()
    recent = connection.execute(
        text("select count(*) from appointments where created_at_web > :since"),
        {"since": now - timedelta(hours=1)},
    ).scalar_one()
    if open_count >= MAX_OPEN_PER_PHONE:
        raise LimitReached("Você já tem três horários marcados. Fale com o salão.")
    if recent >= MAX_PER_HOUR:
        raise LimitReached("Muitos pedidos agora. Tente de novo mais tarde.")


def book(
    connection: Connection,
    company_id: UUID,
    service_id: UUID,
    professional_id: UUID | None,
    starts_at: datetime,
    name: str,
    phone: str,
    now: datetime | None = None,
) -> schemas.Appointment:
    now = now or datetime.now(UTC)
    _check_limits(connection, phone, now)
    day = starts_at.astimezone(agenda._timezone(connection)).date()
    professional = slots(connection, service_id, professional_id, day, now).get(starts_at)
    if professional is None:
        raise agenda.Unavailable
    # Quem digita o telefone de outra pessoa não troca o nome cadastrado.
    known = connection.execute(
        text("select name from customers where phone = :phone"), {"phone": phone}
    ).scalar_one_or_none()
    appointment = agenda.book(
        connection,
        company_id,
        schemas.Book(
            service_id=service_id,
            professional_id=professional,
            starts_at=starts_at,
            customer_name=known or name,
            customer_phone=phone,
        ),
    )
    connection.execute(
        text("update appointments set source = 'web', created_at_web = :now where id = :id"),
        {"now": now, "id": appointment.id},
    )
    return appointment
