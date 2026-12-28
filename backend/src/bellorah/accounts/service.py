"""Cadastro, login e sessões (RF01 a RF04, decisão 0005)."""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import IntegrityError

from bellorah.accounts.schemas import Login, Register
from bellorah.db import tenant

SESSION_TTL = timedelta(days=7)
MAX_FAILURES = 5
FAILURE_WINDOW = timedelta(minutes=15)
RESET_TTL = timedelta(hours=1)
MAX_RESETS = 3  # pedidos por usuário dentro de RESET_TTL

_hasher = PasswordHasher()
# Verificado quando o e-mail não existe, para o tempo de resposta não revelar isso.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))


class EmailTaken(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class TooManyAttempts(Exception):
    pass


class InvalidToken(Exception):
    pass


@dataclass(frozen=True)
class Identity:
    company_id: UUID
    user_id: UUID
    role: str
    email: str


def _token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def _create_session(connection: Connection, company_id: UUID, user_id: UUID) -> str:
    token = secrets.token_urlsafe(32)
    connection.execute(
        text("""
            insert into sessions (token_hash, company_id, user_id, expires_at)
            values (:hash, :company, :user, now() + :ttl)
        """),
        {"hash": _token_hash(token), "company": company_id, "user": user_id, "ttl": SESSION_TTL},
    )
    return token


def register(engine: Engine, data: Register) -> str:
    """Cria a empresa e o dono, e devolve o token da sessão."""
    company_id = uuid4()
    password_hash = _hasher.hash(data.password)
    try:
        with tenant(engine, company_id) as connection:
            connection.execute(
                text("""
                    insert into companies (id, name, phone, address, timezone)
                    values (:id, :name, :phone, :address, :timezone)
                """),
                {
                    "id": company_id,
                    "name": data.company_name,
                    "phone": data.phone,
                    "address": data.address,
                    "timezone": data.timezone,
                },
            )
            user_id = connection.execute(
                text("""
                    insert into users (company_id, email, password_hash, role)
                    values (:company, :email, :hash, 'owner') returning id
                """),
                {"company": company_id, "email": data.email, "hash": password_hash},
            ).scalar_one()
            return _create_session(connection, company_id, user_id)
    except IntegrityError as error:
        if (
            getattr(error.orig, "diag", None)
            and error.orig.diag.constraint_name == "users_email_key"
        ):
            raise EmailTaken from error
        raise


def _verify(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def login(engine: Engine, data: Login) -> str:
    with engine.begin() as connection:
        # Serializa tentativas do mesmo e-mail, para o limite valer em paralelo.
        connection.execute(
            text("select pg_advisory_xact_lock(hashtextextended(:email, 0))"), {"email": data.email}
        )
        failures = connection.execute(
            text("""
                select count(*) from login_failures
                where email = :email and failed_at > now() - :window
            """),
            {"email": data.email, "window": FAILURE_WINDOW},
        ).scalar_one()
        if failures >= MAX_FAILURES:
            raise TooManyAttempts

        user = connection.execute(
            text("select * from auth_find_user(:email)"), {"email": data.email}
        ).one_or_none()
        valid = _verify(user.password_hash if user else _DUMMY_HASH, data.password)
        if user is None or not valid:
            connection.execute(
                text("insert into login_failures (email) values (:email)"), {"email": data.email}
            )
        else:
            connection.execute(
                text("delete from login_failures where email = :email"), {"email": data.email}
            )
    # O erro é lançado fora da transação, para a falha ficar registrada.
    if user is None or not valid:
        raise InvalidCredentials

    with tenant(engine, user.company_id) as connection:
        return _create_session(connection, user.company_id, user.id)


def identify(engine: Engine, token: str) -> Identity | None:
    with engine.connect() as connection:
        session = connection.execute(
            text("select * from auth_find_session(:hash)"), {"hash": _token_hash(token)}
        ).one_or_none()
    if session is None:
        return None
    with tenant(engine, session.company_id) as connection:
        user = connection.execute(
            text("select email, role from users where id = :id"), {"id": session.user_id}
        ).one()
    return Identity(session.company_id, session.user_id, user.role, user.email)


def logout(engine: Engine, identity: Identity, token: str) -> None:
    with tenant(engine, identity.company_id) as connection:
        connection.execute(
            text("delete from sessions where token_hash = :hash"), {"hash": _token_hash(token)}
        )


def request_reset(engine: Engine, email: str) -> str | None:
    """Devolve o token a enviar, ou nada se o e-mail não existe ou já pediu demais."""
    with engine.connect() as connection:
        user = connection.execute(
            text("select * from auth_find_user(:email)"), {"email": email}
        ).one_or_none()
    if user is None:
        return None
    token = secrets.token_urlsafe(32)
    with tenant(engine, user.company_id) as connection:
        connection.execute(text("select 1 from users where id = :id for update"), {"id": user.id})
        connection.execute(text("delete from password_resets where expires_at <= now()"))
        recent = connection.execute(
            text("select count(*) from password_resets where user_id = :id"), {"id": user.id}
        ).scalar_one()
        if recent >= MAX_RESETS:
            return None
        connection.execute(
            text("""
                insert into password_resets (token_hash, company_id, user_id, expires_at)
                values (:hash, :company, :user, now() + :ttl)
            """),
            {
                "hash": _token_hash(token),
                "company": user.company_id,
                "user": user.id,
                "ttl": RESET_TTL,
            },
        )
    return token


def reset_password(engine: Engine, token: str, password: str) -> None:
    """Troca a senha, encerra as sessões e libera o login bloqueado."""
    digest = _token_hash(token)
    password_hash = _hasher.hash(password)
    with engine.connect() as connection:
        found = connection.execute(
            text("select * from auth_find_reset(:hash)"), {"hash": digest}
        ).one_or_none()
    if found is None:
        raise InvalidToken
    with tenant(engine, found.company_id) as connection:
        # Só um uso: quem apagar o pedido primeiro troca a senha.
        used = connection.execute(
            text("delete from password_resets where token_hash = :hash"), {"hash": digest}
        )
        if not used.rowcount:
            raise InvalidToken
        values = {"id": found.user_id, "hash": password_hash}
        email = connection.execute(
            text("update users set password_hash = :hash where id = :id returning email"), values
        ).scalar_one()
        connection.execute(text("delete from sessions where user_id = :id"), values)
        connection.execute(text("delete from password_resets where user_id = :id"), values)
        connection.execute(
            text("delete from login_failures where email = :email"), {"email": email}
        )
