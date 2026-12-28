import logging
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Cookie,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from sqlalchemy import Engine, text

from bellorah.accounts import service
from bellorah.accounts.schemas import (
    Company,
    CompanyIn,
    Forgot,
    Login,
    Register,
    Reset,
    User,
)
from bellorah.db import tenant
from bellorah.ratelimit import per_ip

COOKIE = "bellorah_session"
log = logging.getLogger(__name__)
router = APIRouter()


def get_engine(request: Request) -> Engine:
    return request.app.state.engine


Db = Annotated[Engine, Depends(get_engine)]


def current_identity(
    engine: Db, token: Annotated[str | None, Cookie(alias=COOKIE)] = None
) -> service.Identity:
    identity = service.identify(engine, token) if token else None
    if identity is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Entre novamente.")
    return identity


Current = Annotated[service.Identity, Depends(current_identity)]


def require_owner(identity: Current) -> service.Identity:
    if identity.role != "owner":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Acesso restrito ao dono.")
    return identity


Owner = Annotated[service.Identity, Depends(require_owner)]


def _set_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=int(service.SESSION_TTL.total_seconds()),
        httponly=True,
        secure=request.app.state.settings.cookie_secure,
        samesite="lax",
    )


@router.post(
    "/auth/register",
    status_code=status.HTTP_201_CREATED,
    dependencies=[per_ip("register", 5)],
)
def register(data: Register, engine: Db, request: Request, response: Response) -> None:
    try:
        token = service.register(engine, data)
    except service.EmailTaken:
        raise HTTPException(status.HTTP_409_CONFLICT, "E-mail já cadastrado.") from None
    _set_cookie(request, response, token)


@router.post(
    "/auth/login",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[per_ip("login", 30)],
)
def login(data: Login, engine: Db, request: Request, response: Response) -> None:
    try:
        token = service.login(engine, data)
    except service.TooManyAttempts:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS, "Muitas tentativas. Aguarde 15 minutos."
        ) from None
    except service.InvalidCredentials:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-mail ou senha inválidos.") from None
    _set_cookie(request, response, token)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    identity: Current,
    engine: Db,
    response: Response,
    token: Annotated[str, Cookie(alias=COOKIE)],
) -> None:
    service.logout(engine, identity, token)
    response.delete_cookie(COOKIE)


@router.get("/me")
def me(identity: Current) -> User:
    return User(id=identity.user_id, email=identity.email, role=identity.role)


@router.get("/company")
def company(identity: Current, engine: Db) -> Company:
    with tenant(engine, identity.company_id) as connection:
        row = connection.execute(
            text("select id, name, phone, address, timezone from companies where id = :id"),
            {"id": identity.company_id},
        ).one()
    return Company.model_validate(row._asdict())


@router.put("/company")
def update_company(data: CompanyIn, identity: Owner, engine: Db) -> Company:
    with tenant(engine, identity.company_id) as connection:
        row = connection.execute(
            text("""
                update companies set name = :name, phone = :phone, address = :address,
                    timezone = :timezone
                where id = :id returning id, name, phone, address, timezone
            """),
            {"id": identity.company_id, **data.model_dump()},
        ).one()
    return Company.model_validate(row._asdict())


def _send_reset(state, engine: Engine, email: str) -> None:
    token = service.request_reset(engine, email)
    if token is None:
        return
    # O token vai no fragmento (#), que o navegador não envia a servidores nem a logs.
    link = f"{state.settings.public_url}/redefinir-senha#{token}"
    body = (
        "Para criar uma senha nova no Bellorah, abra o link abaixo. Ele vale por 1 hora.\n\n"
        f"{link}\n\nSe você não pediu, ignore este e-mail."
    )
    try:
        state.mailer.send(email, "Recuperar a senha do Bellorah", body)
    except OSError:  # inclui os erros do SMTP
        log.exception("Falha ao enviar o e-mail de recuperação")


@router.post(
    "/auth/forgot",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[per_ip("forgot", 10)],
)
def forgot(data: Forgot, engine: Db, request: Request, tasks: BackgroundTasks) -> None:
    """Responde igual exista ou não o e-mail; o envio acontece depois da resposta."""
    if not request.app.state.mailer.configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Envio de e-mail não configurado.")
    tasks.add_task(_send_reset, request.app.state, engine, data.email)


@router.post("/auth/reset", status_code=status.HTTP_204_NO_CONTENT)
def reset(data: Reset, engine: Db) -> None:
    try:
        service.reset_password(engine, data.token, data.password)
    except service.InvalidToken:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "Link vencido ou já usado. Peça outro."
        ) from None


@router.get("/users/{user_id}")
def user(user_id: UUID, identity: Owner, engine: Db) -> User:
    with tenant(engine, identity.company_id) as connection:
        row = connection.execute(
            text("select id, email, role from users where id = :id and company_id = :company"),
            {"id": user_id, "company": identity.company_id},
        ).one_or_none()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuário não encontrado.")
    return User.model_validate(row._asdict())
