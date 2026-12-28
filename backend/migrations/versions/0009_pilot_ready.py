"""Presença confirmada e limite de pedidos por endereço IP."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    alter table appointments add column confirmed_at timestamptz;

    -- Sem empresa: vale antes de se saber quem está pedindo.
    create table rate_hits (
        bucket text not null,
        at timestamptz not null default now()
    );
    create index rate_hits_bucket on rate_hits (bucket, at);
    grant select, insert, delete on rate_hits to bellorah_app;
    """)


def downgrade() -> None:
    op.execute("drop table rate_hits; alter table appointments drop column confirmed_at")
