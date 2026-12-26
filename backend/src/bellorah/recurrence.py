"""Datas de um agendamento recorrente (RF39).

Só calcula as datas. Conflitos, folgas e bloqueios são verificados pela agenda.
"""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

HORIZON = timedelta(days=60)


def recurring_starts(
    first_start: datetime, every_weeks: int, timezone: ZoneInfo, now: datetime
) -> list[datetime]:
    """Horários em UTC, no mesmo horário local, até o limite de 60 dias a partir de `now`."""
    if first_start.utcoffset() is None or now.utcoffset() is None:
        raise ValueError("datas precisam ter fuso")
    if every_weeks < 1:
        raise ValueError("every_weeks deve ser 1 ou mais")

    local = first_start.astimezone(timezone)
    limit = now + HORIZON
    starts: list[datetime] = []
    # Somar no horário local mantém o relógio mesmo com mudança de horário de verão.
    while (current := local.astimezone(UTC)) <= limit:
        starts.append(current)
        local += timedelta(weeks=every_weeks)
    return starts
