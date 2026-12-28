"""Resumo do mês: faturamento, faltas, ocupação e vagas recuperadas pela fila."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import Connection, text

from bellorah.scheduling import schemas
from bellorah.scheduling import service as agenda


def _minutes(start: datetime, end: datetime) -> float:
    return max((end - start).total_seconds(), 0) / 60


def month_summary(connection: Connection, month: date) -> schemas.Summary:
    """O mês é o do fuso da empresa."""
    timezone = agenda._timezone(connection)
    first = month.replace(day=1)
    after = (first + timedelta(days=32)).replace(day=1)
    period = {
        "start": datetime.combine(first, time.min, timezone),
        "end": datetime.combine(after, time.min, timezone),
    }
    totals = connection.execute(
        text("""
            select
                count(*) filter (where status = 'booked') as booked,
                count(*) filter (where status = 'done') as done,
                count(*) filter (where status = 'no_show') as no_show,
                count(*) filter (where status = 'cancelled') as cancelled,
                coalesce(sum(price_cents) filter (where status = 'done'), 0) as done_cents,
                coalesce(sum(price_cents) filter (where status = 'booked'), 0) as booked_cents,
                coalesce(sum(extract(epoch from ends_at - starts_at) / 60)
                    filter (where status <> 'cancelled'), 0) as used_minutes
            from appointments where starts_at >= :start and starts_at < :end
        """),
        period,
    ).one()

    shifts = connection.execute(
        text("""
            select w.professional_id, w.weekday, w.start_time, w.end_time
            from working_hours w join professionals p on p.id = w.professional_id and p.active
        """)
    ).all()
    blocks = connection.execute(
        text("""
            select professional_id, starts_at, ends_at from time_off
            where starts_at < :end and ends_at > :start
        """),
        period,
    ).all()
    capacity = 0.0
    day = first
    while day < after:
        for shift in (s for s in shifts if s.weekday == day.weekday()):
            start = datetime.combine(day, shift.start_time, timezone)
            end = datetime.combine(day, shift.end_time, timezone)
            capacity += _minutes(start, end)
            for block in blocks:
                if block.professional_id == shift.professional_id:
                    capacity -= _minutes(max(start, block.starts_at), min(end, block.ends_at))
        day += timedelta(days=1)

    recovered = agenda.recovered(connection, period["start"], period["end"])
    return schemas.Summary(
        booked=totals.booked,
        done=totals.done,
        no_show=totals.no_show,
        cancelled=totals.cancelled,
        done_cents=totals.done_cents,
        booked_cents=totals.booked_cents,
        occupancy=min(float(totals.used_minutes) / capacity, 1) if capacity > 0 else None,
        filled=recovered.filled,
        recovered_cents=recovered.recovered_cents,
    )
