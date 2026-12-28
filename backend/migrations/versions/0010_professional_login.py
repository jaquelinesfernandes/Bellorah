"""Login do profissional: liga o usuário a alguém da equipe (RF04)."""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
    alter table users add column professional_id uuid unique;
    alter table users add constraint users_professional
        foreign key (company_id, professional_id)
        references professionals (company_id, id) on delete cascade;
    """)


def downgrade() -> None:
    op.execute("alter table users drop column professional_id")
