"""Fila de envios no banco (decisão 0008): respostas, avisos e lembretes (RF20 a RF24)."""

import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from cryptography.fernet import Fernet
from sqlalchemy import Connection, Engine, text

from bellorah.db import tenant
from bellorah.messaging.client import MetaClient, SendError
from bellorah.scheduling.schemas import Appointment

log = logging.getLogger(__name__)

REMINDER_LEAD = timedelta(hours=24)
MAX_ATTEMPTS = 5
# Nomes dos modelos que precisam ser aprovados na Meta.
NOTICES = {
    "booked": "confirmacao_agendamento",
    "changed": "aviso_alteracao",
    "cancelled": "aviso_cancelamento",
}
REMINDER = "lembrete_agendamento"


def add(
    connection: Connection,
    company_id: UUID,
    phone: str,
    message: dict[str, Any],
    now: datetime,
    *,
    ttl: timedelta = timedelta(hours=1),
    key: str | None = None,
    appointment: tuple[UUID, datetime] | None = None,
) -> None:
    connection.execute(
        text("""
            insert into outbox (company_id, phone, payload, dedupe_key, appointment_id,
                appointment_start, send_at, expires_at)
            values (:company, :phone, cast(:payload as jsonb), :key, :appointment, :start,
                :now, :expires)
            on conflict (company_id, dedupe_key) do nothing
        """),
        {
            "company": company_id,
            "phone": phone,
            "payload": json.dumps(message),
            "key": key,
            "appointment": appointment[0] if appointment else None,
            "start": appointment[1] if appointment else None,
            "now": now,
            "expires": now + ttl,
        },
    )


def template_params(
    connection: Connection, name: str, service_id: UUID, start: datetime
) -> list[str]:
    row = connection.execute(
        text("""
            select c.name as company, c.timezone, s.name as service
            from companies c join services s on s.company_id = c.id where s.id = :id
        """),
        {"id": service_id},
    ).one()
    local = start.astimezone(ZoneInfo(row.timezone))
    return [name, row.service, row.company, f"{local:%d/%m} às {local:%H:%M}"]


def wants_messages(connection: Connection, phone: str) -> bool:
    connected = connection.execute(text("select 1 from whatsapp_connections")).one_or_none()
    opted_out = connection.execute(
        text("select opted_out from conversations where phone = :phone"), {"phone": phone}
    ).scalar_one_or_none()
    return connected is not None and not opted_out


def notify(connection: Connection, company_id: UUID, appointment: Appointment, kind: str) -> None:
    """Avisa o cliente de algo feito pelo negócio no painel. Usa modelo aprovado."""
    if not wants_messages(connection, appointment.customer_phone):
        return
    message = {
        "type": "template",
        "name": NOTICES[kind],
        "params": template_params(
            connection, appointment.customer_name, appointment.service_id, appointment.starts_at
        ),
    }
    add(
        connection,
        company_id,
        appointment.customer_phone,
        message,
        datetime.now(UTC),
        ttl=timedelta(hours=24),
        key=f"{kind}:{appointment.id}:{appointment.starts_at.timestamp():.0f}",
    )


def schedule_reminders(connection: Connection, company_id: UUID, now: datetime) -> None:
    """Cria os lembretes que já venceram. Quem marcou em cima da hora não recebe."""
    rows = connection.execute(
        text("""
            select a.id, a.service_id, a.starts_at, c.name, c.phone
            from appointments a join customers c on c.id = a.customer_id
            where a.status = 'booked' and a.starts_at > :now and a.starts_at <= :limit
                and a.created_at <= a.starts_at - :lead
        """),
        {"now": now, "limit": now + REMINDER_LEAD, "lead": REMINDER_LEAD},
    ).all()
    for row in rows:
        if not wants_messages(connection, row.phone):
            continue
        message = {
            "type": "template",
            "name": REMINDER,
            "params": template_params(connection, row.name, row.service_id, row.starts_at),
            "buttons": [f"rem_ok:{row.id}", f"mv:{row.id}", f"cx:{row.id}"],
        }
        add(
            connection,
            company_id,
            row.phone,
            message,
            now,
            ttl=row.starts_at - now,
            key=f"reminder:{row.id}:{row.starts_at.timestamp():.0f}",
            appointment=(row.id, row.starts_at),
        )


def _still_valid(connection: Connection, row: Any, now: datetime) -> bool:
    if now >= row.expires_at:
        return False
    if row.appointment_id is None:
        return True
    current = connection.execute(
        text("select starts_at from appointments where id = :id and status = 'booked'"),
        {"id": row.appointment_id},
    ).scalar_one_or_none()
    return current == row.appointment_start and wants_messages(connection, row.phone)


def deliver(
    engine: Engine, company_id: UUID, meta: MetaClient, encryption_key: str, now: datetime
) -> None:
    """Envia o que está vencido, um por transação.

    Se o processo cair entre o envio e a gravação, a mensagem pode sair duas vezes.
    """
    fernet = Fernet(encryption_key)
    while True:
        with tenant(engine, company_id) as connection:
            account = connection.execute(
                text("select phone_number_id, access_token from whatsapp_connections")
            ).one_or_none()
            if account is None:
                return
            row = connection.execute(
                text("""
                    select * from outbox where status = 'pending' and send_at <= :now
                    order by id limit 1 for update skip locked
                """),
                {"now": now},
            ).one_or_none()
            if row is None:
                return
            status, attempts, send_at = "cancelled", row.attempts, row.send_at
            if _still_valid(connection, row, now):
                try:
                    token = fernet.decrypt(account.access_token.encode()).decode()
                    meta.send(account.phone_number_id, token, row.phone, row.payload)
                    status = "sent"
                except SendError as error:
                    attempts += 1
                    status = "failed" if attempts >= MAX_ATTEMPTS else "pending"
                    send_at = now + timedelta(minutes=2**attempts)
                    log.warning("Falha no envio %s da empresa %s: %s", row.id, company_id, error)
            connection.execute(
                text("""
                    update outbox set status = :status, attempts = :attempts, send_at = :send_at,
                        payload = case when :status = 'sent' then '{}'::jsonb else payload end
                    where id = :id
                """),
                {"id": row.id, "status": status, "attempts": attempts, "send_at": send_at},
            )
