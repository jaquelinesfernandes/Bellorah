"""Agenda (RF08 a RF12). A sobreposição é recusada pelo banco (decisão 0006)."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import Connection, text
from sqlalchemy.exc import IntegrityError

from bellorah.scheduling import availability, schemas


class NotFound(Exception):
    pass


class Unavailable(Exception):
    pass


class NotAllowed(Exception):
    pass


SELECT = """
    select a.id, a.professional_id, a.service_id, c.name as customer_name,
        c.phone as customer_phone, a.starts_at, a.ends_at, a.price_cents, a.status,
        y.status as deposit, a.confirmed_at is not null as confirmed
    from appointments a join customers c on c.id = a.customer_id
    left join payments y on y.appointment_id = a.id
"""


def _timezone(connection: Connection) -> ZoneInfo:
    return ZoneInfo(connection.execute(text("select timezone from companies")).scalar_one())


def _bookable(connection: Connection, professional_id: UUID, service_id: UUID):
    """Trava o profissional e devolve o serviço, se ele o executa e ambos estão ativos."""
    connection.execute(
        text("select 1 from professionals where id = :id for update"), {"id": professional_id}
    )
    row = connection.execute(
        text("""
            select s.duration_minutes, s.price_cents from professional_services ps
            join professionals p on p.id = ps.professional_id and p.active
            join services s on s.id = ps.service_id and s.active
            where ps.professional_id = :professional and ps.service_id = :service
        """),
        {"professional": professional_id, "service": service_id},
    ).one_or_none()
    if row is None:
        raise NotFound("Serviço indisponível para este profissional.")
    return row


def _day_agenda(
    connection: Connection,
    professional_id: UUID,
    day: date,
    timezone: ZoneInfo,
    ignore: UUID | None = None,
) -> tuple[list[availability.Shift], list[availability.Period]]:
    """Turnos do dia e períodos ocupados por agendamentos e bloqueios."""
    shifts = connection.execute(
        text("""
            select start_time, end_time from working_hours
            where professional_id = :id and weekday = :weekday
        """),
        {"id": professional_id, "weekday": day.weekday()},
    ).all()
    start = datetime.combine(day, time.min, timezone)
    busy = connection.execute(
        text("""
            select starts_at, ends_at from appointments
            where professional_id = :id and status <> 'cancelled'
                and id is distinct from :ignore and starts_at < :end and ends_at > :start
            union all
            select starts_at, ends_at from time_off
            where professional_id = :id and starts_at < :end and ends_at > :start
        """),
        {
            "id": professional_id,
            "ignore": ignore,
            "start": start,
            "end": start + timedelta(days=1),
        },
    ).all()
    return [tuple(row) for row in shifts], [tuple(row) for row in busy]


def free_slots(
    connection: Connection,
    professional_id: UUID,
    service_id: UUID,
    day: date,
    not_before: datetime | None = None,
    ignore: UUID | None = None,
) -> list[datetime]:
    service = _bookable(connection, professional_id, service_id)
    timezone = _timezone(connection)
    shifts, busy = _day_agenda(connection, professional_id, day, timezone, ignore)
    return availability.free_slots(
        day,
        timedelta(minutes=service.duration_minutes),
        shifts,
        busy,
        timezone,
        not_before=not_before or datetime.now(UTC),
    )


def _check_fits(
    connection: Connection,
    professional_id: UUID,
    starts_at: datetime,
    duration: timedelta,
    ignore: UUID | None = None,
) -> None:
    timezone = _timezone(connection)
    day = starts_at.astimezone(timezone).date()
    shifts, busy = _day_agenda(connection, professional_id, day, timezone, ignore)
    if not availability.fits(starts_at, duration, shifts, busy, timezone):
        raise Unavailable


@contextmanager
def _overlap_as_unavailable() -> Iterator[None]:
    try:
        yield
    except IntegrityError as error:
        if error.orig.diag.constraint_name == "appointments_no_overlap":
            raise Unavailable from error
        raise


def is_free(
    connection: Connection, professional_id: UUID, service_id: UUID, starts_at: datetime
) -> bool:
    """O profissional faz o serviço e o horário o comporta."""
    try:
        service = _bookable(connection, professional_id, service_id)
        duration = timedelta(minutes=service.duration_minutes)
        _check_fits(connection, professional_id, starts_at, duration)
    except (NotFound, Unavailable):
        return False
    return True


def _register_freed(connection: Connection, appointment_id: UUID) -> None:
    """Anota o horário que está prestes a ser liberado, para a fila de vagas (RF28)."""
    connection.execute(
        text("""
            insert into freed_slots (company_id, professional_id, starts_at, freed_by)
            select company_id, professional_id, starts_at, customer_id
            from appointments where id = :id
        """),
        {"id": appointment_id},
    )


def get(connection: Connection, appointment_id: UUID) -> schemas.Appointment:
    row = connection.execute(
        text(SELECT + " where a.id = :id"), {"id": appointment_id}
    ).one_or_none()
    if row is None:
        raise NotFound("Agendamento não encontrado.")
    return schemas.Appointment.model_validate(row._asdict())


def list_between(
    connection: Connection, start: datetime, end: datetime, professional_id: UUID | None
) -> list[schemas.Appointment]:
    condition = " where a.starts_at < :end and a.ends_at > :start"
    if professional_id:
        condition += " and a.professional_id = :professional"
    rows = connection.execute(
        text(SELECT + condition + " order by a.starts_at"),
        {"start": start, "end": end, "professional": professional_id},
    ).all()
    return [schemas.Appointment.model_validate(row._asdict()) for row in rows]


def book(connection: Connection, company_id: UUID, data: schemas.Book) -> schemas.Appointment:
    service = _bookable(connection, data.professional_id, data.service_id)
    duration = timedelta(minutes=service.duration_minutes)
    _check_fits(connection, data.professional_id, data.starts_at, duration)
    customer_id = connection.execute(
        text("""
            insert into customers (company_id, name, phone) values (:company, :name, :phone)
            on conflict (company_id, phone) do update set name = excluded.name
            returning id
        """),
        {"company": company_id, "name": data.customer_name, "phone": data.customer_phone},
    ).scalar_one()
    with _overlap_as_unavailable():
        appointment_id = connection.execute(
            text("""
                insert into appointments (company_id, professional_id, service_id, customer_id,
                    starts_at, ends_at, price_cents)
                values (:company, :professional, :service, :customer, :start, :end, :price)
                returning id
            """),
            {
                "company": company_id,
                "professional": data.professional_id,
                "service": data.service_id,
                "customer": customer_id,
                "start": data.starts_at,
                "end": data.starts_at + duration,
                "price": service.price_cents,
            },
        ).scalar_one()
    return get(connection, appointment_id)


def _booked(connection: Connection, appointment_id: UUID) -> schemas.Appointment:
    connection.execute(
        text("select 1 from appointments where id = :id for update"), {"id": appointment_id}
    )
    appointment = get(connection, appointment_id)
    if appointment.status != "booked":
        raise NotAllowed("Só é possível mudar um agendamento em aberto.")
    return appointment


def reschedule(
    connection: Connection, appointment_id: UUID, data: schemas.Reschedule
) -> schemas.Appointment:
    """Uma única atualização: o horário antigo só é liberado se o novo for garantido."""
    current = _booked(connection, appointment_id)
    _bookable(connection, data.professional_id, current.service_id)
    duration = current.ends_at - current.starts_at
    _check_fits(connection, data.professional_id, data.starts_at, duration, ignore=appointment_id)
    moved = (current.professional_id, current.starts_at) != (data.professional_id, data.starts_at)
    if moved:
        _register_freed(connection, appointment_id)
    with _overlap_as_unavailable():
        connection.execute(
            text("""
                update appointments
                set professional_id = :professional, starts_at = :start, ends_at = :end,
                    -- A confirmação valia para o horário antigo.
                    confirmed_at = case when :moved then null else confirmed_at end
                where id = :id
            """),
            {
                "id": appointment_id,
                "professional": data.professional_id,
                "start": data.starts_at,
                "end": data.starts_at + duration,
                "moved": moved,
            },
        )
    return get(connection, appointment_id)


def cancel(connection: Connection, appointment_id: UUID) -> schemas.Appointment:
    _booked(connection, appointment_id)
    _register_freed(connection, appointment_id)
    return _set_status(connection, appointment_id, "cancelled")


def confirm_presence(connection: Connection, appointment_id: UUID, now: datetime) -> None:
    """A cliente respondeu "Confirmar" ao lembrete."""
    connection.execute(
        text("update appointments set confirmed_at = :now where id = :id and status = 'booked'"),
        {"id": appointment_id, "now": now},
    )


def finish(connection: Connection, appointment_id: UUID, outcome: str) -> schemas.Appointment:
    """Marca como realizado ou falta, só depois do horário de início (RF12)."""
    appointment = _booked(connection, appointment_id)
    if appointment.starts_at > datetime.now(UTC):
        raise NotAllowed("O atendimento ainda não começou.")
    return _set_status(connection, appointment_id, outcome)


def _set_status(connection: Connection, appointment_id: UUID, status: str) -> schemas.Appointment:
    connection.execute(
        text("update appointments set status = :status where id = :id"),
        {"id": appointment_id, "status": status},
    )
    return get(connection, appointment_id)


def waiting(connection: Connection) -> list[schemas.Waiting]:
    rows = connection.execute(
        text("""
            select c.name as customer_name, c.phone as customer_phone, w.service_id,
                w.professional_id, w.date_from, w.date_to
            from waitlist_entries w join customers c on c.id = w.customer_id
            where w.status = 'waiting' and w.date_to >= current_date order by w.created_at
        """)
    ).all()
    return [schemas.Waiting.model_validate(row._asdict()) for row in rows]


def recovered(connection: Connection, start: datetime, end: datetime) -> schemas.Recovered:
    """Cancelamentos e faltas não contam como valor recuperado."""
    row = connection.execute(
        text("""
            select count(*) as filled, coalesce(sum(a.price_cents), 0) as recovered_cents
            from waitlist_offers o join appointments a on a.id = o.appointment_id
            where o.status = 'won' and a.status in ('booked', 'done')
                and a.starts_at >= :start and a.starts_at < :end
        """),
        {"start": start, "end": end},
    ).one()
    return schemas.Recovered.model_validate(row._asdict())
