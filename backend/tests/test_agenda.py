from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

SP = ZoneInfo("America/Sao_Paulo")
DAY = datetime.now(SP).date() + timedelta(days=7)


def at(hour, minute=0):
    return datetime.combine(DAY, time(hour, minute), SP).isoformat()


def setup_salon(client) -> dict[str, str]:
    service = client.post(
        "/services", json={"name": "Corte", "duration_minutes": 60, "price_cents": 5000}
    ).json()["id"]
    professional = client.post("/professionals", json={"name": "Ana"}).json()["id"]
    assert client.put(f"/professionals/{professional}/services", json=[service]).status_code == 204
    shifts = [{"weekday": d, "start_time": "09:00", "end_time": "18:00"} for d in range(7)]
    url = f"/professionals/{professional}/working-hours"
    assert client.put(url, json=shifts).status_code == 204
    return {"service_id": service, "professional_id": professional}


def booking(ids, starts_at, phone="+5511988887777"):
    return ids | {"starts_at": starts_at, "customer_name": "Bia", "customer_phone": phone}


@pytest.fixture
def salon(two_companies):
    alfa, _ = two_companies
    return alfa, setup_salon(alfa)


def slots(client, ids):
    response = client.get("/availability", params=ids | {"day": DAY.isoformat()})
    return [datetime.fromisoformat(s).astimezone(SP).strftime("%H:%M") for s in response.json()]


def test_agendar_ocupa_o_horario_e_cancelar_libera(salon):
    client, ids = salon
    assert "10:00" in slots(client, ids)

    created = client.post("/appointments", json=booking(ids, at(10)))
    assert created.status_code == 201
    assert created.json()["price_cents"] == 5000
    assert "10:00" not in slots(client, ids)
    assert client.post("/appointments", json=booking(ids, at(10, 30))).status_code == 409

    assert client.post(f"/appointments/{created.json()['id']}/cancel").status_code == 200
    assert "10:00" in slots(client, ids)


def test_pedidos_simultaneos_criam_um_so_agendamento(salon):
    client, ids = salon
    payloads = [booking(ids, at(10), phone=f"+55119888800{i:02}") for i in range(8)]

    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda p: client.post("/appointments", json=p).status_code, payloads))

    assert sorted(codes) == [201] + [409] * 7


def test_o_banco_recusa_sobreposicao_mesmo_sem_a_aplicacao(salon, database):
    client, ids = salon
    client.post("/appointments", json=booking(ids, at(10)))

    with pytest.raises(IntegrityError, match="appointments_no_overlap"), database.begin() as db:
        db.execute(
            text("""
                insert into appointments (company_id, professional_id, service_id, customer_id,
                    starts_at, ends_at, price_cents)
                select company_id, professional_id, service_id, customer_id, starts_at, ends_at, 0
                from appointments
            """)
        )


def test_remarcacao_que_falha_mantem_o_horario_antigo(salon):
    client, ids = salon
    first = client.post("/appointments", json=booking(ids, at(10))).json()
    client.post("/appointments", json=booking(ids, at(14), phone="+5511977776666"))
    url = f"/appointments/{first['id']}/reschedule"
    professional = ids["professional_id"]

    busy = client.post(url, json={"professional_id": professional, "starts_at": at(14)})
    assert busy.status_code == 409
    assert "10:00" not in slots(client, ids)

    # Mover 30 minutos não conflita com o próprio agendamento.
    moved = client.post(url, json={"professional_id": professional, "starts_at": at(10, 30)})
    assert moved.status_code == 200


def test_bloqueio(salon):
    client, ids = salon
    url = f"/professionals/{ids['professional_id']}/time-off"

    created = client.post(url, json={"starts_at": at(9), "ends_at": at(12)})
    assert created.status_code == 201
    assert slots(client, ids)[0] == "12:00"
    assert client.post("/appointments", json=booking(ids, at(10))).status_code == 409

    client.post("/appointments", json=booking(ids, at(15)))
    over = client.post(url, json={"starts_at": at(14), "ends_at": at(17)})
    assert over.status_code == 409


def test_visao_por_periodo_e_status(salon, database):
    client, ids = salon
    created = client.post("/appointments", json=booking(ids, at(10))).json()
    period = {"start": at(0), "end": at(23, 59)}

    assert [a["id"] for a in client.get("/appointments", params=period).json()] == [created["id"]]

    url = f"/appointments/{created['id']}/status"
    assert client.post(url, json={"status": "no_show"}).status_code == 409
    with database.begin() as db:
        db.execute(
            text("""
                update appointments set starts_at = :start, ends_at = :start + interval '1 hour'
            """),
            {"start": datetime.now(UTC) - timedelta(hours=2)},
        )
    assert client.post(url, json={"status": "no_show"}).json()["status"] == "no_show"


def test_outra_empresa_nao_le_nem_altera(two_companies):
    alfa, beta = two_companies
    ids = setup_salon(alfa)
    appointment = alfa.post("/appointments", json=booking(ids, at(10))).json()["id"]
    professional, service = ids["professional_id"], ids["service_id"]
    base = f"/professionals/{professional}"
    period = {"start": at(0), "end": at(23, 59)}

    assert beta.get("/services").json() == []
    assert beta.get("/professionals").json() == []
    assert beta.get("/appointments", params=period).json() == []
    assert beta.get("/availability", params=ids | {"day": DAY.isoformat()}).status_code == 404
    assert beta.get(f"{base}/working-hours").status_code == 404
    assert beta.put(f"{base}/working-hours", json=[]).status_code == 404
    assert beta.get(f"{base}/time-off").status_code == 404
    assert beta.post("/appointments", json=booking(ids, at(11))).status_code == 404
    assert beta.post(f"/appointments/{appointment}/cancel").status_code == 404
    body = {"name": "x", "duration_minutes": 30, "price_cents": 0}
    assert beta.put(f"/services/{service}", json=body).status_code == 404
    own = beta.post("/professionals", json={"name": "Carla"}).json()["id"]
    assert beta.put(f"/professionals/{own}/services", json=[service]).status_code == 404
    assert len(alfa.get("/appointments", params=period).json()) == 1
