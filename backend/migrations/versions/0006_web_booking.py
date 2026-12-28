"""Link de agendamento na web."""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    alter table companies add column slug text unique
        check (slug ~ '^[a-z0-9](-?[a-z0-9])*$' and length(slug) between 3 and 40);
    alter table appointments add column source text not null default 'panel'
        check (source in ('panel', 'web'));
    alter table appointments add column created_at_web timestamptz;

    -- A página pública só conhece o endereço: é preciso achar a empresa por ele.
    create function company_by_slug(p_slug text) returns uuid
    language sql stable security definer set search_path = public, pg_temp
    as $$ select id from companies where slug = p_slug $$;
    revoke all on function company_by_slug(text) from public;
    grant execute on function company_by_slug(text) to bellorah_app;
    """)


def downgrade() -> None:
    op.execute("""
    drop function company_by_slug(text);
    alter table appointments drop column source, drop column created_at_web;
    alter table companies drop column slug;
    """)
