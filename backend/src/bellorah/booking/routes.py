"""Rotas do link de agendamento: as públicas e a configuração pelo dono."""

import re
from dataclasses import asdict
from datetime import UTC, date, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import AfterValidator, AwareDatetime, BaseModel, StringConstraints
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError

from bellorah.accounts.routes import Db, Owner
from bellorah.accounts.schemas import Text
from bellorah.booking import service as booking
from bellorah.db import tenant
from bellorah.messaging import outbox
from bellorah.phone import normalize_phone

router = APIRouter()


def _slug(value: str) -> str:
    value = value.strip().lower()
    if not (3 <= len(value) <= 40 and re.fullmatch(r"[a-z0-9](-?[a-z0-9])*", value)):
        raise ValueError("use de 3 a 40 letras sem acento, números e hífens")
    return value


def _phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) in (10, 11):  # sem o código do Brasil
        digits = f"55{digits}"
    if not 12 <= len(digits) <= 15:
        raise ValueError("informe o telefone com DDD")
    return normalize_phone(digits)


class LinkIn(BaseModel):
    slug: Annotated[str, AfterValidator(_slug)] | None


class Request_(BaseModel):
    service_id: UUID
    professional_id: UUID | None = None
    starts_at: AwareDatetime
    name: Text
    phone: Annotated[str, StringConstraints(max_length=25), AfterValidator(_phone)]
    website: str = ""  # campo invisível: só um robô preenche


class Person(BaseModel):
    id: UUID
    name: str


class Offer(BaseModel):
    id: UUID
    name: str
    duration_minutes: int
    price_cents: int
    professionals: list[Person]


class Page(BaseModel):
    name: str
    address: str
    phone: str
    timezone: str
    services: list[Offer]


class Deposit(BaseModel):
    id: UUID
    amount_cents: int
    qr_code: str
    expires_at: datetime


class Booked(BaseModel):
    starts_at: datetime
    service: str
    professional: str
    deposit: Deposit | None = None


@router.get("/booking-link")
def link(identity: Owner, engine: Db) -> LinkIn:
    with tenant(engine, identity.company_id) as connection:
        return LinkIn(slug=connection.execute(text("select slug from companies")).scalar_one())


@router.put("/booking-link")
def set_link(data: LinkIn, identity: Owner, engine: Db) -> LinkIn:
    try:
        with tenant(engine, identity.company_id) as connection:
            connection.execute(text("update companies set slug = :slug"), {"slug": data.slug})
    except IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Esse endereço já está em uso.") from None
    return data


def _company(engine: Engine, slug: str) -> UUID:
    with engine.connect() as connection:
        found = connection.execute(
            text("select company_by_slug(:slug)"), {"slug": slug}
        ).scalar_one()
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Página não encontrada.")
    return found


@router.get("/public/{slug}")
def page(slug: str, engine: Db) -> Page:
    with tenant(engine, _company(engine, slug)) as connection:
        company = connection.execute(
            text("select name, address, phone, timezone from companies")
        ).one()
        rows = connection.execute(
            text("""
                select s.id, s.name, s.duration_minutes, s.price_cents,
                    p.id as professional_id, p.name as professional
                from professional_services ps
                join professionals p on p.id = ps.professional_id and p.active
                join services s on s.id = ps.service_id and s.active
                order by s.name, s.id, p.name
            """)
        ).all()
    offers: dict[UUID, Offer] = {}
    for row in rows:
        offer = offers.setdefault(row.id, Offer(**row._asdict(), professionals=[]))
        offer.professionals.append(Person(id=row.professional_id, name=row.professional))
    return Page(**company._asdict(), services=list(offers.values()))


@router.get("/public/{slug}/slots")
def slots(
    slug: str, service_id: UUID, day: date, engine: Db, professional_id: UUID | None = None
) -> list[AwareDatetime]:
    with tenant(engine, _company(engine, slug)) as connection:
        now = datetime.now(UTC)
        return list(booking.slots(connection, service_id, professional_id, day, now))


@router.post("/public/{slug}/appointments", status_code=status.HTTP_201_CREATED)
def book(slug: str, data: Request_, engine: Db, request: Request) -> Booked:
    if data.website:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Pedido recusado.")
    company_id = _company(engine, slug)
    try:
        with tenant(engine, company_id) as connection:
            appointment = booking.book(
                connection,
                company_id,
                data.service_id,
                data.professional_id,
                data.starts_at,
                data.name,
                data.phone,
            )
            charge = request.app.state.payments.charge(connection, company_id, appointment)
            outbox.notify(connection, company_id, appointment, "booked")
            names = connection.execute(
                text("""
                    select s.name as service, p.name as professional
                    from services s, professionals p where s.id = :s and p.id = :p
                """),
                {"s": appointment.service_id, "p": appointment.professional_id},
            ).one()
    except booking.LimitReached as error:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, str(error)) from None
    deposit = Deposit(**asdict(charge)) if charge else None
    return Booked(starts_at=appointment.starts_at, deposit=deposit, **names._asdict())


@router.get("/public/{slug}/payments/{payment_id}")
def payment_status(slug: str, payment_id: UUID, engine: Db) -> dict[str, str]:
    with tenant(engine, _company(engine, slug)) as connection:
        found = connection.execute(
            text("select status from payments where id = :id"), {"id": payment_id}
        ).scalar_one_or_none()
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pagamento não encontrado.")
    return {"status": found}
