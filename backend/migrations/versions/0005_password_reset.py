"""Recuperação de senha (RF02)."""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    create table password_resets (
        token_hash bytea primary key,
        company_id uuid not null,
        user_id uuid not null,
        expires_at timestamptz not null,
        created_at timestamptz not null default now(),
        foreign key (company_id, user_id)
            references users (company_id, id) on delete cascade
    );
    create index password_resets_user on password_resets (company_id, user_id);
    alter table password_resets enable row level security;
    create policy own_company on password_resets using (company_id = current_company_id());
    grant select, insert, update, delete on password_resets to bellorah_app;

    -- O link chega sem sessão: é preciso achar a empresa pelo token.
    create function auth_find_reset(p_token_hash bytea)
    returns table (company_id uuid, user_id uuid)
    language sql stable security definer set search_path = public, pg_temp
    as $$
        select company_id, user_id from password_resets
        where token_hash = p_token_hash and expires_at > now()
    $$;
    revoke all on function auth_find_reset(bytea) from public;
    grant execute on function auth_find_reset(bytea) to bellorah_app;
    """)


def downgrade() -> None:
    op.execute("drop function auth_find_reset(bytea); drop table password_resets")
