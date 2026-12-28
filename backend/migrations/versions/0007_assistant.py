"""Assistente de IA: liga/desliga por salão, áudio recebido e limite de uso."""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    alter table companies add column ai_enabled boolean not null default false;
    alter table inbound_messages add column media_id text;

    create table ai_usage (
        company_id uuid not null references companies (id) on delete cascade,
        day date not null,
        phone text not null,
        requests int not null default 0,
        primary key (company_id, day, phone)
    );
    alter table ai_usage enable row level security;
    create policy own_company on ai_usage using (company_id = current_company_id());
    grant select, insert, update, delete on ai_usage to bellorah_app;
    """)


def downgrade() -> None:
    op.execute("""
    drop table ai_usage;
    alter table inbound_messages drop column media_id;
    alter table companies drop column ai_enabled;
    """)
