"""Cria um salão fictício com agenda, equipe e fila, para demonstração e testes manuais.

    DEMO_PASSWORD=... python -m bellorah.demo

Usa as mesmas regras da agenda. Não envia mensagens. Não vincule um WhatsApp de verdade a
este salão: os telefones são inventados e podem pertencer a alguém.
"""

import os
import random
import sys
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import Connection, Engine, create_engine, text

from bellorah.accounts import service as accounts
from bellorah.accounts.schemas import Register
from bellorah.catalog import routes as catalog
from bellorah.catalog.schemas import ProfessionalIn, ServiceIn, Shift
from bellorah.config import Settings
from bellorah.conversation import waitlist
from bellorah.db import assert_rls_applies, tenant
from bellorah.scheduling import schemas
from bellorah.scheduling import service as agenda

TIMEZONE = "America/Sao_Paulo"
DAYS_BEFORE, DAYS_AFTER = 14, 14
LONG_AGO = datetime(2000, 1, 1, tzinfo=UTC)

SERVICES = [  # nome, minutos, preço em centavos
    ("Corte feminino", 60, 9000),
    ("Escova", 45, 6000),
    ("Coloração", 120, 18000),
    ("Hidratação", 45, 8000),
    ("Manicure", 45, 4000),
    ("Pedicure", 45, 4500),
    ("Design de sobrancelhas", 30, 4000),
]
TEAM = {  # profissional: serviços que executa
    "Ana Souza": ["Corte feminino", "Escova", "Coloração", "Hidratação"],
    "Carla Lima": ["Corte feminino", "Escova", "Hidratação", "Design de sobrancelhas"],
    "Júlia Rocha": ["Manicure", "Pedicure", "Design de sobrancelhas"],
}
CUSTOMERS = [
    "Beatriz Alves",
    "Camila Nunes",
    "Daniela Prado",
    "Elisa Campos",
    "Fernanda Dias",
    "Gabriela Melo",
    "Helena Castro",
    "Isabela Pires",
    "Larissa Moura",
    "Mariana Teles",
    "Natália Reis",
    "Patrícia Luz",
]


def _phone(index: int) -> str:
    return f"+55119000000{index:02d}"


def seed(engine: Engine, email: str, password: str, today: date | None = None) -> str:
    """Cria o salão inteiro e devolve o endereço do link de agendamento.

    Falha se o e-mail já existir, sem mudar nada.
    """
    timezone = ZoneInfo(TIMEZONE)
    today = today or datetime.now(timezone).date()
    token = accounts.register(
        engine,
        Register(
            company_name="Studio Demonstração",
            phone="+5511900000000",
            address="Rua Fictícia, 100",
            timezone=TIMEZONE,
            email=email,
            password=password,
        ),
    )
    owner = accounts.identify(engine, token)
    accounts.logout(engine, owner, token)

    services = {
        name: catalog.create_service(
            ServiceIn(name=name, duration_minutes=minutes, price_cents=cents), owner, engine
        ).id
        for name, minutes, cents in SERVICES
    }
    # Terça a sábado o dia todo, com almoço. Segunda e domingo fechado.
    shifts = [
        Shift(weekday=day, start_time=start, end_time=end)
        for day in range(1, 6)
        for start, end in ((time(9), time(12)), (time(13), time(18)))
    ]
    team = {}
    for name, offered in TEAM.items():
        professional = catalog.create_professional(ProfessionalIn(name=name), owner, engine).id
        catalog.set_services(professional, [services[s] for s in offered], owner, engine)
        catalog.set_working_hours(professional, shifts, owner, engine)
        team[professional] = [services[s] for s in offered]

    with tenant(engine, owner.company_id) as connection:
        _fill_agenda(connection, owner.company_id, team, today, timezone)
        _fill_waitlist(connection, owner.company_id, services, today, timezone)
        slug = f"demo-{owner.company_id.hex[:6]}"
        connection.execute(text("update companies set slug = :slug"), {"slug": slug})
        _fill_extras(connection, owner.company_id, team, today, timezone)
    # Um login de profissional, com a mesma senha, para testar a visão da equipe.
    token = accounts.invite(engine, owner.company_id, next(iter(team)), professional_email(email))
    accounts.reset_password(engine, token, password)
    return slug


def professional_email(owner_email: str) -> str:
    return f"ana.{owner_email}"


def _fill_agenda(connection: Connection, company_id, team, today, timezone) -> None:
    # Sorteio fixo: a mesma data gera sempre a mesma agenda.
    dice = random.Random(today.toordinal())
    now = datetime.now(UTC)
    for offset in range(-DAYS_BEFORE, DAYS_AFTER + 1):
        day = today + timedelta(days=offset)
        for professional, offered in team.items():
            for _ in range(dice.randint(2, 4)):
                wanted = dice.choice(offered)
                free = agenda.free_slots(connection, professional, wanted, day, not_before=LONG_AGO)
                if not free:
                    continue
                customer = dice.randrange(len(CUSTOMERS))
                booked = agenda.book(
                    connection,
                    company_id,
                    schemas.Book(
                        service_id=wanted,
                        professional_id=professional,
                        starts_at=dice.choice(free).astimezone(timezone),
                        customer_name=CUSTOMERS[customer],
                        customer_phone=_phone(customer + 1),
                    ),
                )
                if booked.starts_at < now:
                    outcome = "no_show" if dice.random() < 0.08 else "done"
                    agenda.finish(connection, booked.id, outcome)


def _fill_waitlist(connection: Connection, company_id, services, today, timezone) -> None:
    """Dois pedidos na fila e duas vagas já recuperadas por ela."""
    for customer, service in ((10, "Coloração"), (11, "Manicure")):
        waitlist.join(
            connection,
            company_id,
            _phone(customer + 1),
            services[service],
            None,
            today,
            today + timedelta(days=7),
        )
    # Atendimentos do mês que aparecem como preenchidos pela fila (RF29).
    month = datetime.combine(today.replace(day=1), time.min, timezone)
    filled = connection.execute(
        text("""
            select id, professional_id, service_id, customer_id, starts_at from appointments
            where status in ('booked', 'done') and starts_at >= :month
            order by starts_at limit 2
        """),
        {"month": month},
    ).all()
    for appointment in filled:
        values = {"company": company_id, **appointment._asdict()}
        values["day"] = appointment.starts_at.astimezone(timezone).date()
        values["other"] = connection.execute(
            text("select id from customers where id <> :customer_id order by name limit 1"),
            values,
        ).scalar_one()
        values["slot"] = connection.execute(
            text("""
                insert into freed_slots
                    (company_id, professional_id, starts_at, freed_by, closed)
                values (:company, :professional_id, :starts_at, :other, true) returning id
            """),
            values,
        ).scalar_one()
        values["entry"] = connection.execute(
            text("""
                insert into waitlist_entries
                    (company_id, customer_id, service_id, date_from, date_to, status)
                values (:company, :customer_id, :service_id, :day, :day, 'fulfilled')
                returning id
            """),
            values,
        ).scalar_one()
        connection.execute(
            text("""
                insert into waitlist_offers
                    (company_id, entry_id, slot_id, status, expires_at, appointment_id)
                values (:company, :entry, :slot, 'won', :starts_at, :id)
            """),
            values,
        )


def _fill_extras(connection: Connection, company_id, team, today, timezone) -> None:
    """Cancelamentos, uma folga e sinais já resolvidos.

    Não há sinal pendente nem conta do Mercado Pago: o agendador tentaria consultar um
    pagamento que não existe.
    """
    upcoming = (
        connection.execute(
            text("""
                select id from appointments where status = 'booked' and starts_at > now()
                order by starts_at, id limit 6
            """)
        )
        .scalars()
        .all()
    )
    for appointment in upcoming[:2]:
        agenda.cancel(connection, appointment)
    for number, (appointment, status) in enumerate(
        zip(upcoming[2:], ("paid", "paid", "paid", "expired"), strict=False)
    ):
        connection.execute(
            text("""
                insert into payments (company_id, appointment_id, amount_cents, provider_id,
                    qr_code, status, expires_at)
                select company_id, id, greatest(price_cents * 30 / 100, 1), :provider,
                    'demonstracao', :status, now() from appointments where id = :id
            """),
            {"id": appointment, "provider": f"demo-{number}", "status": status},
        )
        if status == "expired":
            agenda.cancel(connection, appointment)
    day = today + timedelta(days=DAYS_AFTER + 1)
    connection.execute(
        text("""
            insert into time_off (company_id, professional_id, starts_at, ends_at)
            values (:company, :professional, :start, :end)
        """),
        {
            "company": company_id,
            "professional": next(iter(team)),
            "start": datetime.combine(day, time.min, timezone),
            "end": datetime.combine(day + timedelta(days=7), time.min, timezone),
        },
    )


def main() -> None:
    email = os.getenv("DEMO_EMAIL", "demo@studio.example.com")
    password = os.getenv("DEMO_PASSWORD")
    # Sem senha padrão: o repositório é público e o salão pode estar em um servidor.
    if not password:
        sys.exit("Defina DEMO_PASSWORD (10 caracteres ou mais).")
    engine = create_engine(Settings().database_url, hide_parameters=True)
    assert_rls_applies(engine)
    try:
        slug = seed(engine, email, password)
    except accounts.EmailTaken:
        sys.exit(f"Já existe uma conta {email}. Use outro em DEMO_EMAIL.")
    print(f"Salão de demonstração criado. Entre com {email} e a senha que você definiu.")
    print(f"Link de agendamento: {Settings().public_url}/agendar/{slug}")
    print(f"Profissional: entre com {professional_email(email)} e a mesma senha.")


if __name__ == "__main__":
    main()
