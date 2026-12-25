"""Cálculo de horários livres (RF08). Regras puras, sem banco."""

from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

STEP = timedelta(minutes=15)

Period = tuple[datetime, datetime]
Shift = tuple[time, time]


def _working_periods(day: date, shifts: Sequence[Shift], timezone: ZoneInfo) -> list[Period]:
    return [
        (
            datetime.combine(day, start, timezone).astimezone(UTC),
            datetime.combine(day, end, timezone).astimezone(UTC),
        )
        for start, end in shifts
    ]


def fits(
    start: datetime,
    duration: timedelta,
    shifts: Sequence[Shift],
    busy: Sequence[Period],
    timezone: ZoneInfo,
) -> bool:
    """O atendimento cabe inteiro em um turno e não toca horário ocupado.

    `shifts` são os turnos do dia da semana de `start` no fuso da empresa.
    """
    end = start + duration
    day = start.astimezone(timezone).date()
    inside = any(a <= start and end <= b for a, b in _working_periods(day, shifts, timezone))
    return inside and all(end <= a or start >= b for a, b in busy)


def free_slots(
    day: date,
    duration: timedelta,
    shifts: Sequence[Shift],
    busy: Sequence[Period],
    timezone: ZoneInfo,
    not_before: datetime,
) -> list[datetime]:
    """Inícios possíveis no dia, em UTC, de 15 em 15 minutos a partir do começo do turno."""
    slots = []
    for start, end in _working_periods(day, shifts, timezone):
        current = start
        while current + duration <= end:
            if current >= not_before and fits(current, duration, shifts, busy, timezone):
                slots.append(current)
            current += STEP
    return slots
