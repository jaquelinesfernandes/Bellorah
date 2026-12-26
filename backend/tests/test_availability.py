from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from bellorah.scheduling.availability import fits, free_slots

SP = ZoneInfo("America/Sao_Paulo")
DAY = date(2027, 1, 4)
SHIFTS = [(time(9), time(12)), (time(13), time(15))]
EARLY = datetime(2027, 1, 1, tzinfo=UTC)


def at(hour, minute=0):
    return datetime(2027, 1, 4, hour, minute, tzinfo=SP).astimezone(UTC)


def local(slots):
    return [slot.astimezone(SP).strftime("%H:%M") for slot in slots]


def test_respeita_turnos_e_o_intervalo():
    slots = free_slots(DAY, timedelta(hours=1), SHIFTS, [], SP, EARLY)

    assert local(slots)[0] == "09:00"
    assert "11:00" in local(slots) and "11:15" not in local(slots)
    assert "12:00" not in local(slots)
    assert local(slots)[-1] == "14:00"


def test_horario_ocupado_libera_as_bordas():
    slots = local(free_slots(DAY, timedelta(minutes=30), SHIFTS, [(at(10), at(11))], SP, EARLY))

    assert "09:30" in slots and "11:00" in slots
    assert not {"09:45", "10:00", "10:45"} & set(slots)


def test_nao_oferece_horario_passado():
    slots = free_slots(DAY, timedelta(hours=1), SHIFTS, [], SP, not_before=at(13, 30))

    assert local(slots) == ["13:30", "13:45", "14:00"]


def test_atendimento_nao_cabe_entre_dois_turnos():
    assert not fits(at(11, 30), timedelta(hours=2), SHIFTS, [], SP)
    assert fits(at(9, 10), timedelta(hours=1), SHIFTS, [], SP)
