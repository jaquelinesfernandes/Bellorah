from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from bellorah.recurrence import recurring_starts

SP = ZoneInfo("America/Sao_Paulo")


def test_repete_a_cada_duas_semanas_dentro_de_60_dias():
    now = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
    first = datetime(2027, 1, 4, 10, 0, tzinfo=SP)

    starts = recurring_starts(first, 2, SP, now)

    assert [s.astimezone(SP).strftime("%d/%m %H:%M") for s in starts] == [
        "04/01 10:00",
        "18/01 10:00",
        "01/02 10:00",
        "15/02 10:00",
        "01/03 10:00",
    ]
    assert all(s.utcoffset() == timedelta(0) for s in starts)


def test_limite_de_60_dias_e_inclusivo():
    now = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)

    assert recurring_starts(now + timedelta(days=60), 1, SP, now) == [now + timedelta(days=60)]
    assert recurring_starts(now + timedelta(days=60, minutes=1), 1, SP, now) == []


def test_mantem_o_horario_local_na_mudanca_de_horario_de_verao():
    ny = ZoneInfo("America/New_York")
    now = datetime(2027, 3, 1, tzinfo=UTC)

    starts = recurring_starts(datetime(2027, 3, 8, 10, 0, tzinfo=ny), 1, ny, now)

    assert {s.astimezone(ny).hour for s in starts} == {10}
    assert {s.hour for s in starts} == {15, 14}


@pytest.mark.parametrize(
    ("first", "every"),
    [
        (datetime(2027, 1, 4, 10, 0, tzinfo=UTC).replace(tzinfo=None), 1),
        (datetime(2027, 1, 4, 10, 0, tzinfo=UTC), 0),
    ],
)
def test_recusa_entrada_invalida(first, every):
    with pytest.raises(ValueError):
        recurring_starts(first, every, SP, datetime(2027, 1, 1, tzinfo=UTC))
