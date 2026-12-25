"""Fila de vagas (RF27 a RF29).

Quem cancela ou remarca libera um horário (`freed_slots`). Ele é oferecido a poucas
pessoas por vez, da mais antiga na fila em diante; fica com quem aceitar primeiro,
e quem garante isso é a restrição de sobreposição do banco (decisão 0006).
"""

from datetime import date, datetime, timedelta
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import Connection, text

from bellorah.messaging import outbox
from bellorah.scheduling import service as agenda
from bellorah.scheduling.schemas import Appointment, Book

BATCH = 3  # cada oferta é uma mensagem paga pelo negócio
OFFER_TTL = timedelta(minutes=30)
MIN_NOTICE = timedelta(hours=1)
MAX_WAITING = 3
TEMPLATE = "vaga_liberada"


class QueueFull(Exception):
    pass


def join(
    connection: Connection,
    company_id: UUID,
    phone: str,
    service_id: UUID,
    professional_id: UUID | None,
    date_from: date,
    date_to: date,
) -> None:
    customer_id = connection.execute(
        text("select id from customers where phone = :phone"), {"phone": phone}
    ).scalar_one()
    values = {
        "company": company_id,
        "customer": customer_id,
        "service": service_id,
        "professional": professional_id,
        "start": date_from,
        "end": date_to,
    }
    waiting = connection.execute(
        text("""
            select count(*) from waitlist_entries
            where customer_id = :customer and status = 'waiting' and date_to >= :start
        """),
        values,
    ).scalar_one()
    if waiting >= MAX_WAITING:
        raise QueueFull
    connection.execute(
        text("""
            insert into waitlist_entries
                (company_id, customer_id, service_id, professional_id, date_from, date_to)
            values (:company, :customer, :service, :professional, :start, :end)
            on conflict do nothing
        """),
        values,
    )


def entries(connection: Connection, phone: str, today: date) -> list[Any]:
    return list(
        connection.execute(
            text("""
                select w.id, w.date_from, w.date_to, s.name as service
                from waitlist_entries w
                join customers c on c.id = w.customer_id and c.phone = :phone
                join services s on s.id = w.service_id
                where w.status = 'waiting' and w.date_to >= :today order by w.created_at
            """),
            {"phone": phone, "today": today},
        ).all()
    )


def leave(connection: Connection, phone: str, entry_id: UUID | None = None) -> int:
    """Sai de um pedido, ou de todos quando `entry_id` é omitido."""
    condition = " and w.id = :id" if entry_id else ""
    return connection.execute(
        text(
            """
            update waitlist_entries w set status = 'removed' from customers c
            where c.id = w.customer_id and c.phone = :phone and w.status = 'waiting'
            """
            + condition
        ),
        {"phone": phone, "id": entry_id},
    ).rowcount


def _close(connection: Connection, slot_id: int) -> None:
    connection.execute(text("update freed_slots set closed = true where id = :id"), {"id": slot_id})


def _candidates(connection: Connection, slot: Any, day: date) -> list[Any]:
    return list(
        connection.execute(
            text("""
                select w.id, w.service_id, c.name, c.phone from waitlist_entries w
                join customers c on c.id = w.customer_id
                where w.status = 'waiting' and :day between w.date_from and w.date_to
                    and (w.professional_id is null or w.professional_id = :professional)
                    and w.customer_id <> :freed_by
                    and not exists (select 1 from waitlist_offers o
                        where o.entry_id = w.id and o.slot_id = :slot)
                    and not exists (select 1 from conversations v
                        where v.phone = c.phone and v.opted_out)
                order by w.created_at
            """),
            {
                "day": day,
                "professional": slot.professional_id,
                "freed_by": slot.freed_by,
                "slot": slot.id,
            },
        ).all()
    )


def offer(connection: Connection, company_id: UUID, now: datetime) -> None:
    """Oferece os horários liberados que não têm oferta em andamento."""
    company = connection.execute(text("select name, timezone from companies")).one()
    timezone = ZoneInfo(company.timezone)
    slots = connection.execute(
        text("select * from freed_slots where not closed order by id for update skip locked")
    ).all()
    for slot in slots:
        if slot.starts_at < now + MIN_NOTICE:
            _close(connection, slot.id)
            continue
        live = connection.execute(
            text("""
                select count(*) from waitlist_offers
                where slot_id = :slot and status = 'open' and expires_at > :now
            """),
            {"slot": slot.id, "now": now},
        ).scalar_one()
        if live:
            continue
        local = slot.starts_at.astimezone(timezone)
        chosen = []
        for candidate in _candidates(connection, slot, local.date()):
            if agenda.is_free(
                connection, slot.professional_id, candidate.service_id, slot.starts_at
            ):
                chosen.append(candidate)
            if len(chosen) == BATCH:
                break
        if not chosen:
            # Quem entrar na fila depois já vê o horário livre no agendamento normal.
            _close(connection, slot.id)
        for candidate in chosen:
            offer_id = connection.execute(
                text("""
                    insert into waitlist_offers (company_id, entry_id, slot_id, expires_at)
                    values (:company, :entry, :slot, :expires) returning id
                """),
                {
                    "company": company_id,
                    "entry": candidate.id,
                    "slot": slot.id,
                    "expires": now + OFFER_TTL,
                },
            ).scalar_one()
            if not outbox.wants_messages(connection, candidate.phone):
                continue
            params = outbox.template_params(
                connection, candidate.name, candidate.service_id, slot.starts_at
            )
            message = {
                "type": "template",
                "name": TEMPLATE,
                "params": params,
                "buttons": [f"win:{offer_id}", f"skip:{offer_id}"],
            }
            outbox.add(
                connection,
                company_id,
                candidate.phone,
                message,
                now,
                ttl=OFFER_TTL,
                key=f"offer:{offer_id}",
            )


def _offer(connection: Connection, phone: str, offer_id: UUID) -> Any:
    return connection.execute(
        text("""
            select o.id, o.status, o.slot_id, o.entry_id, f.starts_at, f.professional_id,
                w.service_id, w.status as entry_status, c.name
            from waitlist_offers o
            join freed_slots f on f.id = o.slot_id
            join waitlist_entries w on w.id = o.entry_id
            join customers c on c.id = w.customer_id and c.phone = :phone
            where o.id = :id for update of o
        """),
        {"phone": phone, "id": offer_id},
    ).one_or_none()


def decline(connection: Connection, phone: str, offer_id: UUID) -> bool:
    found = _offer(connection, phone, offer_id)
    if found is None or found.status != "open":
        return False
    connection.execute(
        text("update waitlist_offers set status = 'declined' where id = :id"), {"id": offer_id}
    )
    return True


def accept(
    connection: Connection, company_id: UUID, phone: str, offer_id: UUID, now: datetime
) -> Appointment | None:
    """Agenda o horário oferecido. Devolve None se a vaga não está mais disponível."""
    found = _offer(connection, phone, offer_id)
    if (
        found is None
        or found.status != "open"
        or found.entry_status != "waiting"
        or found.starts_at < now + MIN_NOTICE
    ):
        return None
    try:
        with connection.begin_nested():
            done = agenda.book(
                connection,
                company_id,
                Book(
                    service_id=found.service_id,
                    professional_id=found.professional_id,
                    starts_at=found.starts_at,
                    customer_name=found.name,
                    customer_phone=phone,
                ),
            )
    except (agenda.Unavailable, agenda.NotFound):
        return None
    connection.execute(
        text("""
            update waitlist_offers set status = case when id = :id then 'won' else 'lost' end,
                appointment_id = case when id = :id then cast(:appointment as uuid) end
            where slot_id = :slot and (id = :id or status = 'open')
        """),
        {"id": offer_id, "slot": found.slot_id, "appointment": done.id},
    )
    connection.execute(
        text("update waitlist_entries set status = 'fulfilled' where id = :id"),
        {"id": found.entry_id},
    )
    _close(connection, found.slot_id)
    return done
