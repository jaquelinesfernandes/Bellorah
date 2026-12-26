"""Serviços, profissionais, jornadas, bloqueios, clientes e agendamentos."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TABLES = (
    "services",
    "professionals",
    "professional_services",
    "working_hours",
    "time_off",
    "customers",
    "appointments",
)


def upgrade() -> None:
    # As chaves estrangeiras incluem company_id porque a checagem delas ignora o RLS.
    op.execute("""
    create extension if not exists btree_gist;

    create table services (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null references companies (id) on delete cascade,
        name text not null check (length(name) between 1 and 120),
        duration_minutes int not null check (duration_minutes between 5 and 720),
        price_cents int not null check (price_cents >= 0),
        active boolean not null default true,
        unique (company_id, id)
    );

    create table professionals (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null references companies (id) on delete cascade,
        name text not null check (length(name) between 1 and 120),
        active boolean not null default true,
        unique (company_id, id)
    );

    create table professional_services (
        company_id uuid not null,
        professional_id uuid not null,
        service_id uuid not null,
        primary key (company_id, professional_id, service_id),
        foreign key (company_id, professional_id)
            references professionals (company_id, id) on delete cascade,
        foreign key (company_id, service_id)
            references services (company_id, id) on delete cascade
    );

    -- weekday: 0 é segunda-feira. O intervalo de almoço é o vão entre duas linhas.
    create table working_hours (
        company_id uuid not null,
        professional_id uuid not null,
        weekday smallint not null check (weekday between 0 and 6),
        start_time time not null,
        end_time time not null check (end_time > start_time),
        primary key (company_id, professional_id, weekday, start_time),
        foreign key (company_id, professional_id)
            references professionals (company_id, id) on delete cascade
    );

    create table time_off (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null,
        professional_id uuid not null,
        starts_at timestamptz not null,
        ends_at timestamptz not null check (ends_at > starts_at),
        foreign key (company_id, professional_id)
            references professionals (company_id, id) on delete cascade
    );
    create index time_off_period on time_off (company_id, professional_id, starts_at);

    create table customers (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null references companies (id) on delete cascade,
        name text not null check (length(name) between 1 and 120),
        phone text not null,
        unique (company_id, phone),
        unique (company_id, id)
    );

    create table appointments (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null,
        professional_id uuid not null,
        service_id uuid not null,
        customer_id uuid not null,
        starts_at timestamptz not null,
        ends_at timestamptz not null check (ends_at > starts_at),
        price_cents int not null check (price_cents >= 0),
        status text not null default 'booked'
            check (status in ('booked', 'done', 'no_show', 'cancelled')),
        created_at timestamptz not null default now(),
        foreign key (company_id, professional_id) references professionals (company_id, id),
        foreign key (company_id, service_id) references services (company_id, id),
        foreign key (company_id, customer_id) references customers (company_id, id),
        constraint appointments_no_overlap exclude using gist (
            professional_id with =, tstzrange(starts_at, ends_at) with &&
        ) where (status <> 'cancelled')
    );
    create index appointments_period on appointments (company_id, starts_at);
    """)
    for table in TABLES:
        op.execute(f"""
            alter table {table} enable row level security;
            create policy own_company on {table} using (company_id = current_company_id());
            grant select, insert, update, delete on {table} to bellorah_app;
        """)


def downgrade() -> None:
    op.execute(f"drop table {', '.join(reversed(TABLES))}")
