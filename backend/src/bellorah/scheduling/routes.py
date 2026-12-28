from datetime import date, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import AwareDatetime

from bellorah.accounts.routes import Db, Owner
from bellorah.db import tenant
from bellorah.messaging import outbox
from bellorah.scheduling import erasure, report, schemas, service

# Só o dono por enquanto: o vínculo entre login e profissional ainda não existe (RF04).
router = APIRouter()
MAX_RANGE = timedelta(days=62)


@router.get("/availability")
def availability(
    professional_id: UUID, service_id: UUID, day: date, identity: Owner, engine: Db
) -> list[AwareDatetime]:
    with tenant(engine, identity.company_id) as connection:
        return service.free_slots(connection, professional_id, service_id, day)


@router.get("/waitlist")
def waitlist(identity: Owner, engine: Db) -> list[schemas.Waiting]:
    with tenant(engine, identity.company_id) as connection:
        return service.waiting(connection)


@router.get("/waitlist/report")
def waitlist_report(
    identity: Owner,
    engine: Db,
    start: Annotated[AwareDatetime, Query()],
    end: Annotated[AwareDatetime, Query()],
) -> schemas.Recovered:
    """Vagas preenchidas pela fila no período do atendimento (RF29)."""
    with tenant(engine, identity.company_id) as connection:
        return service.recovered(connection, start, end)


@router.post("/customers/erase")
def erase_customer(data: schemas.Erase, identity: Owner, engine: Db) -> schemas.Erased:
    """Por POST, para o telefone não ficar no endereço nem nos logs."""
    with tenant(engine, identity.company_id) as connection:
        found, cancelled = erasure.erase(connection, data.phone)
    return schemas.Erased(found=found, cancelled=cancelled)


@router.get("/reports/month")
def month_report(
    identity: Owner,
    engine: Db,
    month: Annotated[str, Query(pattern=r"^20\d{2}-(0[1-9]|1[0-2])$")],
) -> schemas.Summary:
    with tenant(engine, identity.company_id) as connection:
        return report.month_summary(connection, date.fromisoformat(f"{month}-01"))


@router.get("/appointments")
def list_appointments(
    identity: Owner,
    engine: Db,
    start: Annotated[AwareDatetime, Query()],
    end: Annotated[AwareDatetime, Query()],
    professional_id: UUID | None = None,
) -> list[schemas.Appointment]:
    if not start < end <= start + MAX_RANGE:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Período inválido.")
    with tenant(engine, identity.company_id) as connection:
        return service.list_between(connection, start, end, professional_id)


@router.post("/appointments", status_code=status.HTTP_201_CREATED)
def book(data: schemas.Book, identity: Owner, engine: Db) -> schemas.Appointment:
    with tenant(engine, identity.company_id) as connection:
        appointment = service.book(connection, identity.company_id, data)
        outbox.notify(connection, identity.company_id, appointment, "booked")
        return appointment


@router.post("/appointments/{appointment_id}/reschedule")
def reschedule(
    appointment_id: UUID, data: schemas.Reschedule, identity: Owner, engine: Db
) -> schemas.Appointment:
    with tenant(engine, identity.company_id) as connection:
        appointment = service.reschedule(connection, appointment_id, data)
        outbox.notify(connection, identity.company_id, appointment, "changed")
        return appointment


@router.post("/appointments/{appointment_id}/cancel")
def cancel(appointment_id: UUID, identity: Owner, engine: Db) -> schemas.Appointment:
    with tenant(engine, identity.company_id) as connection:
        appointment = service.cancel(connection, appointment_id)
        outbox.notify(connection, identity.company_id, appointment, "cancelled")
        return appointment


@router.post("/appointments/{appointment_id}/status")
def set_status(
    appointment_id: UUID, data: schemas.SetStatus, identity: Owner, engine: Db
) -> schemas.Appointment:
    with tenant(engine, identity.company_id) as connection:
        return service.finish(connection, appointment_id, data.status)
