"""Acesso ao banco com a empresa definida por transação (decisão 0004)."""

from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from sqlalchemy import Connection, Engine, text


@contextmanager
def tenant(engine: Engine, company_id: UUID) -> Iterator[Connection]:
    """Transação que só enxerga a empresa informada. Faz commit ao sair sem erro."""
    with engine.begin() as connection:
        connection.execute(
            text("select set_config('app.company_id', :id, true)"), {"id": str(company_id)}
        )
        yield connection


def assert_rls_applies(engine: Engine) -> None:
    """Impede subir a aplicação com um papel que ignore o Row Level Security."""
    with engine.connect() as connection:
        bypasses = connection.execute(
            text("""
                select r.rolsuper or r.rolbypassrls or exists (
                    select 1 from pg_tables t
                    where t.schemaname = 'public' and pg_has_role(t.tableowner, 'member')
                )
                from pg_roles r where r.rolname = current_user
            """)
        ).scalar_one()
    if bypasses:
        raise RuntimeError("DATABASE_URL usa um papel que ignora o Row Level Security")
