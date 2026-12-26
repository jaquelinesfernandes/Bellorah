"""Conexão com a Meta, conversas, confirmações pendentes e envios."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TABLES = (
    "whatsapp_connections",
    "conversations",
    "inbound_messages",
    "pending_proposals",
    "outbox",
)


def upgrade() -> None:
    op.execute("""
    create table whatsapp_connections (
        company_id uuid primary key references companies (id) on delete cascade,
        phone_number_id text not null unique,
        access_token text not null  -- cifrado pela aplicação
    );

    create table conversations (
        company_id uuid not null references companies (id) on delete cascade,
        phone text not null,
        state jsonb not null default '{}',
        paused_until timestamptz,
        opted_out boolean not null default false,
        primary key (company_id, phone)
    );

    create table inbound_messages (
        seq bigint generated always as identity primary key,
        company_id uuid not null references companies (id) on delete cascade,
        wamid text not null,
        phone text not null,
        reply_id text,
        body text,
        processed_at timestamptz,
        attempts int not null default 0,
        unique (company_id, wamid)
    );
    create index inbound_pending on inbound_messages (company_id, phone, seq)
        where processed_at is null;

    create table pending_proposals (
        company_id uuid not null references companies (id) on delete cascade,
        phone text not null,
        id text not null,
        action text not null check (action in ('book', 'reschedule', 'cancel')),
        service_id uuid,
        professional_id uuid,
        starts_at timestamptz,
        appointment_id uuid,
        expires_at timestamptz not null,
        primary key (company_id, phone)
    );

    create table outbox (
        id bigint generated always as identity primary key,
        company_id uuid not null references companies (id) on delete cascade,
        phone text not null,
        payload jsonb not null,
        dedupe_key text,
        appointment_id uuid,
        appointment_start timestamptz,
        send_at timestamptz not null,
        expires_at timestamptz not null,
        status text not null default 'pending'
            check (status in ('pending', 'sent', 'failed', 'cancelled')),
        attempts int not null default 0,
        unique (company_id, dedupe_key)
    );
    create index outbox_pending on outbox (company_id, send_at) where status = 'pending';

    -- Atravessam empresas: o webhook e o agendador ainda não sabem de qual se trata.
    create function auth_company_by_number(p_number text) returns uuid
    language sql stable security definer set search_path = public, pg_temp
    as $$ select company_id from whatsapp_connections where phone_number_id = p_number $$;

    create function connected_companies() returns setof uuid
    language sql stable security definer set search_path = public, pg_temp
    as $$ select company_id from whatsapp_connections $$;

    revoke all on function auth_company_by_number(text), connected_companies() from public;
    grant execute on function auth_company_by_number(text), connected_companies() to bellorah_app;
    """)
    for table in TABLES:
        op.execute(f"""
            alter table {table} enable row level security;
            create policy own_company on {table} using (company_id = current_company_id());
            grant select, insert, update, delete on {table} to bellorah_app;
        """)


def downgrade() -> None:
    op.execute("drop function auth_company_by_number(text); drop function connected_companies()")
    op.execute(f"drop table {', '.join(TABLES)}")
