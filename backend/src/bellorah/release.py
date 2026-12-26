"""Prepara o banco antes de cada publicação: papel da aplicação e migrações.

    python -m bellorah.release

Usa MIGRATION_DATABASE_URL (dono das tabelas) e cria, ou atualiza a senha, do papel
que aparece em DATABASE_URL (decisão 0004).
"""

import os

from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy import create_engine, make_url


def ensure_app_role(owner_url: str, app_url: str) -> None:
    app = make_url(app_url)
    if not app.username or not app.password:
        raise SystemExit("DATABASE_URL precisa de usuário e senha.")
    if app.username == make_url(owner_url).username:
        raise SystemExit("DATABASE_URL não pode usar o dono das tabelas.")
    engine = create_engine(owner_url, hide_parameters=True)
    with engine.begin() as connection:
        cursor = connection.connection.cursor()
        cursor.execute("select 1 from pg_roles where rolname = %s", (app.username,))
        action = "alter" if cursor.fetchone() else "create"
        cursor.execute(
            sql.SQL(action + " role {} login password {}").format(
                sql.Identifier(app.username), sql.Literal(app.password)
            )
        )
    engine.dispose()


def main() -> None:
    ensure_app_role(os.environ["MIGRATION_DATABASE_URL"], os.environ["DATABASE_URL"])
    command.upgrade(Config("alembic.ini"), "head")


if __name__ == "__main__":
    main()
