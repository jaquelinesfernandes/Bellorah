"""Sinal por Pix (RF38, decisão 0012)."""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

TABLES = ("payment_accounts", "payments")


def upgrade() -> None:
    op.execute("""
    create table payment_accounts (
        company_id uuid primary key references companies (id) on delete cascade,
        access_token text not null,  -- cifrado pela aplicação
        deposit_percent int not null check (deposit_percent between 0 and 100)
    );

    create table payments (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null references companies (id) on delete cascade,
        appointment_id uuid not null unique references appointments (id) on delete cascade,
        amount_cents int not null check (amount_cents > 0),
        provider_id text not null,
        qr_code text not null,
        status text not null default 'pending' check (status in ('pending', 'paid', 'expired')),
        expires_at timestamptz not null,
        created_at timestamptz not null default now()
    );
    create index payments_pending on payments (company_id) where status = 'pending';

    -- O agendador ainda não sabe de qual empresa se trata.
    create function companies_awaiting_payment() returns setof uuid
    language sql stable security definer set search_path = public, pg_temp
    as $$ select distinct company_id from payments where status = 'pending' $$;
    revoke all on function companies_awaiting_payment() from public;
    grant execute on function companies_awaiting_payment() to bellorah_app;
    """)
    for table in TABLES:
        op.execute(f"""
            alter table {table} enable row level security;
            create policy own_company on {table} using (company_id = current_company_id());
            grant select, insert, update, delete on {table} to bellorah_app;
        """)


def downgrade() -> None:
    op.execute("drop function companies_awaiting_payment(); drop table payments, payment_accounts")
