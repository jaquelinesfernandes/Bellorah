"""Fila de vagas: pedidos, horários liberados e ofertas."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TABLES = ("waitlist_entries", "freed_slots", "waitlist_offers")


def upgrade() -> None:
    op.execute("""
    create table waitlist_entries (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null,
        customer_id uuid not null,
        service_id uuid not null,
        professional_id uuid,  -- nulo: qualquer um
        date_from date not null,
        date_to date not null check (date_to >= date_from),
        status text not null default 'waiting'
            check (status in ('waiting', 'fulfilled', 'removed')),
        created_at timestamptz not null default now(),
        unique (company_id, id),
        foreign key (company_id, customer_id) references customers (company_id, id),
        foreign key (company_id, service_id) references services (company_id, id),
        foreign key (company_id, professional_id) references professionals (company_id, id)
    );
    create unique index waitlist_once on waitlist_entries
        (company_id, customer_id, service_id, professional_id, date_from, date_to)
        nulls not distinct where status = 'waiting';

    create table freed_slots (
        id bigint generated always as identity primary key,
        company_id uuid not null,
        professional_id uuid not null,
        starts_at timestamptz not null,
        freed_by uuid not null,  -- cliente que liberou; não recebe a oferta
        closed boolean not null default false,
        unique (company_id, id),
        foreign key (company_id, professional_id) references professionals (company_id, id),
        foreign key (company_id, freed_by) references customers (company_id, id)
    );
    create index freed_open on freed_slots (company_id, starts_at) where not closed;

    create table waitlist_offers (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null,
        entry_id uuid not null,
        slot_id bigint not null,
        status text not null default 'open'
            check (status in ('open', 'declined', 'won', 'lost')),
        expires_at timestamptz not null,
        appointment_id uuid references appointments (id),
        unique (company_id, entry_id, slot_id),
        foreign key (company_id, entry_id) references waitlist_entries (company_id, id),
        foreign key (company_id, slot_id) references freed_slots (company_id, id)
    );
    """)
    for table in TABLES:
        op.execute(f"""
            alter table {table} enable row level security;
            create policy own_company on {table} using (company_id = current_company_id());
            grant select, insert, update, delete on {table} to bellorah_app;
        """)


def downgrade() -> None:
    op.execute(f"drop table {', '.join(reversed(TABLES))}")
