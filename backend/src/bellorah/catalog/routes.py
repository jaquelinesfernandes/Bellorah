"""Serviços, profissionais, jornadas e bloqueios (RF05 a RF07)."""

from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import Connection, text

from bellorah.accounts.routes import Current, Db, Owner, agenda_scope
from bellorah.catalog import schemas
from bellorah.db import tenant

router = APIRouter()


def not_found(what: str) -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, f"{what} não encontrado.")


def lock_professional(connection: Connection, professional_id: UUID) -> None:
    """Serializa mudanças na agenda do profissional até o fim da transação."""
    found = connection.execute(
        text("select 1 from professionals where id = :id for update"), {"id": professional_id}
    ).one_or_none()
    if found is None:
        raise not_found("Profissional")


def check_own(identity: Current, professional_id: UUID) -> None:
    """O profissional só consulta a própria jornada e os próprios bloqueios."""
    if agenda_scope(identity) not in (None, professional_id):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao dono.")


@router.get("/services")
def list_services(identity: Current, engine: Db) -> list[schemas.Service]:
    with tenant(engine, identity.company_id) as connection:
        rows = connection.execute(text("select * from services order by name")).mappings().all()
    return [schemas.Service.model_validate(dict(row)) for row in rows]


@router.post("/services", status_code=status.HTTP_201_CREATED)
def create_service(data: schemas.ServiceIn, identity: Owner, engine: Db) -> schemas.Service:
    with tenant(engine, identity.company_id) as connection:
        new_id = connection.execute(
            text("""
                insert into services (company_id, name, duration_minutes, price_cents, active)
                values (:company, :name, :duration_minutes, :price_cents, :active) returning id
            """),
            {"company": identity.company_id, **data.model_dump()},
        ).scalar_one()
    return schemas.Service(id=new_id, **data.model_dump())


@router.put("/services/{service_id}")
def update_service(
    service_id: UUID, data: schemas.ServiceIn, identity: Owner, engine: Db
) -> schemas.Service:
    with tenant(engine, identity.company_id) as connection:
        result = connection.execute(
            text("""
                update services set name = :name, duration_minutes = :duration_minutes,
                    price_cents = :price_cents, active = :active
                where id = :id
            """),
            {"id": service_id, **data.model_dump()},
        )
        if result.rowcount == 0:
            raise not_found("Serviço")
    return schemas.Service(id=service_id, **data.model_dump())


@router.get("/professionals")
def list_professionals(identity: Current, engine: Db) -> list[schemas.Professional]:
    with tenant(engine, identity.company_id) as connection:
        rows = (
            connection.execute(
                text("""
                    select p.id, p.name, p.active,
                        coalesce(array_agg(ps.service_id) filter (where ps.service_id is not null),
                                 '{}') as service_ids
                    from professionals p
                    left join professional_services ps on ps.professional_id = p.id
                    group by p.id order by p.name
                """)
            )
            .mappings()
            .all()
        )
    return [schemas.Professional.model_validate(dict(row)) for row in rows]


@router.post("/professionals", status_code=status.HTTP_201_CREATED)
def create_professional(
    data: schemas.ProfessionalIn, identity: Owner, engine: Db
) -> schemas.Professional:
    with tenant(engine, identity.company_id) as connection:
        new_id = connection.execute(
            text("""
                insert into professionals (company_id, name, active)
                values (:company, :name, :active) returning id
            """),
            {"company": identity.company_id, **data.model_dump()},
        ).scalar_one()
    return schemas.Professional(id=new_id, **data.model_dump())


@router.put("/professionals/{professional_id}", status_code=status.HTTP_204_NO_CONTENT)
def update_professional(
    professional_id: UUID, data: schemas.ProfessionalIn, identity: Owner, engine: Db
) -> None:
    with tenant(engine, identity.company_id) as connection:
        lock_professional(connection, professional_id)
        connection.execute(
            text("update professionals set name = :name, active = :active where id = :id"),
            {"id": professional_id, **data.model_dump()},
        )


@router.put("/professionals/{professional_id}/services", status_code=status.HTTP_204_NO_CONTENT)
def set_services(
    professional_id: UUID, service_ids: list[UUID], identity: Owner, engine: Db
) -> None:
    wanted = list(set(service_ids))
    with tenant(engine, identity.company_id) as connection:
        lock_professional(connection, professional_id)
        known = connection.execute(
            text("select count(*) from services where id = any(:ids)"), {"ids": wanted}
        ).scalar_one()
        if known != len(wanted):
            raise not_found("Serviço")
        connection.execute(
            text("delete from professional_services where professional_id = :id"),
            {"id": professional_id},
        )
        for service_id in wanted:
            connection.execute(
                text("""
                    insert into professional_services (company_id, professional_id, service_id)
                    values (:company, :professional, :service)
                """),
                {
                    "company": identity.company_id,
                    "professional": professional_id,
                    "service": service_id,
                },
            )


@router.get("/professionals/{professional_id}/working-hours")
def get_working_hours(professional_id: UUID, identity: Current, engine: Db) -> list[schemas.Shift]:
    check_own(identity, professional_id)
    with tenant(engine, identity.company_id) as connection:
        lock_professional(connection, professional_id)
        rows = (
            connection.execute(
                text("""
                    select weekday, start_time, end_time from working_hours
                    where professional_id = :id order by weekday, start_time
                """),
                {"id": professional_id},
            )
            .mappings()
            .all()
        )
    return [schemas.Shift.model_validate(dict(row)) for row in rows]


@router.put(
    "/professionals/{professional_id}/working-hours", status_code=status.HTTP_204_NO_CONTENT
)
def set_working_hours(
    professional_id: UUID, shifts: schemas.Shifts, identity: Owner, engine: Db
) -> None:
    """Substitui a jornada inteira. Não altera agendamentos já marcados."""
    with tenant(engine, identity.company_id) as connection:
        lock_professional(connection, professional_id)
        connection.execute(
            text("delete from working_hours where professional_id = :id"), {"id": professional_id}
        )
        for shift in shifts:
            connection.execute(
                text("""
                    insert into working_hours
                        (company_id, professional_id, weekday, start_time, end_time)
                    values (:company, :professional, :weekday, :start_time, :end_time)
                """),
                {
                    "company": identity.company_id,
                    "professional": professional_id,
                    **shift.model_dump(),
                },
            )


@router.get("/professionals/{professional_id}/time-off")
def list_time_off(professional_id: UUID, identity: Current, engine: Db) -> list[schemas.TimeOff]:
    check_own(identity, professional_id)
    with tenant(engine, identity.company_id) as connection:
        lock_professional(connection, professional_id)
        rows = (
            connection.execute(
                text("""
                    select id, starts_at, ends_at from time_off
                    where professional_id = :id and ends_at > now() order by starts_at
                """),
                {"id": professional_id},
            )
            .mappings()
            .all()
        )
    return [schemas.TimeOff.model_validate(dict(row)) for row in rows]


@router.post("/professionals/{professional_id}/time-off", status_code=status.HTTP_201_CREATED)
def create_time_off(
    professional_id: UUID, data: schemas.TimeOffIn, identity: Owner, engine: Db
) -> schemas.TimeOff:
    with tenant(engine, identity.company_id) as connection:
        lock_professional(connection, professional_id)
        conflicts = connection.execute(
            text("""
                select count(*) from appointments
                where professional_id = :id and status = 'booked'
                    and starts_at < :ends_at and ends_at > :starts_at
            """),
            {"id": professional_id, **data.model_dump()},
        ).scalar_one()
        if conflicts:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                f"Há {conflicts} agendamento(s) no período. Remarque ou cancele antes.",
            )
        new_id = connection.execute(
            text("""
                insert into time_off (company_id, professional_id, starts_at, ends_at)
                values (:company, :professional, :starts_at, :ends_at) returning id
            """),
            {"company": identity.company_id, "professional": professional_id, **data.model_dump()},
        ).scalar_one()
    return schemas.TimeOff(id=new_id, **data.model_dump())


@router.delete("/time-off/{time_off_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_time_off(time_off_id: UUID, identity: Owner, engine: Db) -> None:
    with tenant(engine, identity.company_id) as connection:
        result = connection.execute(
            text("delete from time_off where id = :id"), {"id": time_off_id}
        )
        if result.rowcount == 0:
            raise not_found("Bloqueio")
