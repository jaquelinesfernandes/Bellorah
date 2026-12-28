"""Exclusão dos dados de uma cliente, a pedido (LGPD)."""

from datetime import UTC, datetime

from sqlalchemy import Connection, text

from bellorah.conversation import waitlist
from bellorah.scheduling import service as agenda

# Tudo o que guarda o telefone, o que ela escreveu ou o que foi enviado a ela.
BY_PHONE = ("conversations", "inbound_messages", "pending_proposals", "outbox", "ai_usage")


def erase(connection: Connection, phone: str) -> tuple[bool, int]:
    """Apaga o que identifica a pessoa e cancela os horários futuros dela.

    O histórico de atendimentos fica, sem nome nem telefone, para o faturamento do salão.
    Devolve se havia algo e quantos horários foram cancelados.
    """
    customer = connection.execute(
        text("select id from customers where phone = :phone for update"), {"phone": phone}
    ).scalar_one_or_none()
    cancelled = 0
    if customer is not None:
        waitlist.leave(connection, phone)
        upcoming = connection.execute(
            text("""
                select id from appointments
                where customer_id = :id and status = 'booked' and starts_at > :now
            """),
            {"id": customer, "now": datetime.now(UTC)},
        ).scalars()
        for appointment in upcoming.all():
            agenda.cancel(connection, appointment)
            cancelled += 1
        connection.execute(
            text("""
                update customers set name = 'Cliente removida', phone = 'removido-' || id
                where id = :id
            """),
            {"id": customer},
        )
    removed = 0
    for table in BY_PHONE:
        statement = text(f"delete from {table} where phone = :phone")
        removed += connection.execute(statement, {"phone": phone}).rowcount
    return customer is not None or removed > 0, cancelled
