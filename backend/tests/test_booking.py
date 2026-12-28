"""Agendamento pelo link público."""

from datetime import UTC, datetime, timedelta

import pytest

from .test_agenda import setup_salon


def open_day(client, slug, service) -> tuple[str, list[str]]:
    for ahead in range(1, 30):
        day = (datetime.now(UTC) + timedelta(days=ahead)).date().isoformat()
        found = client.get(f"/public/{slug}/slots", params={"service_id": service, "day": day})
        if found.json():
            return day, found.json()
    raise AssertionError("sem horários livres")


@pytest.fixture
def salon(two_companies, new_client):
    alfa, beta = two_companies
    setup_salon(alfa)
    assert alfa.put("/booking-link", json={"slug": "Studio-Alfa"}).status_code == 200
    visitor = new_client()
    page = visitor.get("/public/studio-alfa").json()
    return alfa, beta, visitor, page["services"][0]["id"]


def request(service, start, phone="(11) 98888-7777", name="Maria"):
    return {"service_id": service, "starts_at": start, "name": name, "phone": phone}


def test_visitor_books_without_login(salon):
    alfa, _, visitor, service = salon
    day, times = open_day(visitor, "studio-alfa", service)
    url = "/public/studio-alfa/appointments"

    done = visitor.post(url, json=request(service, times[0]))

    assert done.status_code == 201
    assert visitor.post(url, json=request(service, times[0])).status_code == 409
    window = {"start": f"{day}T00:00:00-03:00", "end": f"{day}T23:59:00-03:00"}
    (saved,) = alfa.get("/appointments", params=window).json()
    assert saved["customer_phone"] == "+5511988887777"


def test_stranger_cannot_rename_a_customer(salon):
    alfa, _, visitor, service = salon
    day, times = open_day(visitor, "studio-alfa", service)
    url = "/public/studio-alfa/appointments"
    visitor.post(url, json=request(service, times[0]))
    visitor.post(url, json=request(service, times[-1], name="Outra Pessoa"))
    window = {"start": f"{day}T00:00:00-03:00", "end": f"{day}T23:59:00-03:00"}
    assert {a["customer_name"] for a in alfa.get("/appointments", params=window).json()} == {
        "Maria"
    }


def test_limit_per_phone_and_hidden_field(salon):
    _, _, visitor, service = salon
    url = "/public/studio-alfa/appointments"
    robot = request(service, "2030-01-01T10:00:00-03:00") | {"website": "http://spam"}
    assert visitor.post(url, json=robot).status_code == 422
    for _ in range(3):
        _, times = open_day(visitor, "studio-alfa", service)
        assert visitor.post(url, json=request(service, times[0])).status_code == 201
    _, times = open_day(visitor, "studio-alfa", service)
    assert visitor.post(url, json=request(service, times[0])).status_code == 429


def test_links_are_unique_and_scoped(salon):
    alfa, beta, visitor, service = salon
    assert beta.put("/booking-link", json={"slug": "studio-alfa"}).status_code == 409
    assert beta.put("/booking-link", json={"slug": "a b"}).status_code == 422
    beta.put("/booking-link", json={"slug": "beta"})
    assert visitor.get("/public/beta").json()["services"] == []
    # Serviço de um salão pedido pelo endereço de outro.
    query = {"service_id": service, "day": datetime.now(UTC).date().isoformat()}
    assert visitor.get("/public/beta/slots", params=query).json() == []
    alfa.put("/booking-link", json={"slug": None})
    assert visitor.get("/public/studio-alfa").status_code == 404
