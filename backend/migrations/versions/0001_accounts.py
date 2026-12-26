"""Empresas, usuários, sessões e separação entre empresas."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    create table companies (
        id uuid primary key,
        name text not null check (length(name) between 1 and 120),
        phone text not null,
        address text not null,
        timezone text not null,
        created_at timestamptz not null default now()
    );

    create table users (
        id uuid primary key default gen_random_uuid(),
        company_id uuid not null references companies (id) on delete cascade,
        email text not null unique check (email = lower(email)),
        password_hash text not null,
        role text not null check (role in ('owner', 'professional')),
        created_at timestamptz not null default now(),
        unique (company_id, id)
    );

    create table sessions (
        token_hash bytea primary key,
        company_id uuid not null,
        user_id uuid not null,
        expires_at timestamptz not null,
        created_at timestamptz not null default now(),
        foreign key (company_id, user_id)
            references users (company_id, id) on delete cascade
    );
    create index sessions_user on sessions (company_id, user_id);

    -- Sem empresa: é consultada antes de se saber quem está entrando.
    create table login_failures (
        email text not null,
        failed_at timestamptz not null default now()
    );
    create index login_failures_email on login_failures (email, failed_at);

    create function current_company_id() returns uuid language sql stable
    as $$ select nullif(current_setting('app.company_id', true), '')::uuid $$;

    alter table companies enable row level security;
    alter table users enable row level security;
    alter table sessions enable row level security;

    create policy own_company on companies using (id = current_company_id());
    create policy own_company on users using (company_id = current_company_id());
    create policy own_company on sessions using (company_id = current_company_id());

    -- Únicas consultas que atravessam empresas: acontecem antes da autenticação.
    create function auth_find_user(p_email text)
    returns table (id uuid, company_id uuid, password_hash text)
    language sql stable security definer set search_path = public, pg_temp
    as $$ select id, company_id, password_hash from users where email = p_email $$;

    create function auth_find_session(p_token_hash bytea)
    returns table (company_id uuid, user_id uuid)
    language sql stable security definer set search_path = public, pg_temp
    as $$
        select company_id, user_id from sessions
        where token_hash = p_token_hash and expires_at > now()
    $$;

    revoke all on function auth_find_user(text), auth_find_session(bytea) from public;
    grant execute on function auth_find_user(text), auth_find_session(bytea) to bellorah_app;

    grant usage on schema public to bellorah_app;
    grant select, insert, update on companies to bellorah_app;
    grant select, insert, update, delete on users, sessions, login_failures to bellorah_app;
    """)


def downgrade() -> None:
    op.execute("""
    drop function auth_find_session(bytea);
    drop function auth_find_user(text);
    drop table login_failures, sessions, users, companies;
    drop function current_company_id();
    """)
