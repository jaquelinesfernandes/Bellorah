"""Conexão do número (RF13) e webhook da Meta."""

import hashlib
import hmac
import json
import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any

from cryptography.fernet import Fernet
from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, StringConstraints
from sqlalchemy import Engine, text
from sqlalchemy.exc import IntegrityError
from starlette.concurrency import run_in_threadpool

from bellorah.accounts.routes import Db, Owner
from bellorah.conversation.processor import PAUSE
from bellorah.db import tenant
from bellorah.messaging.client import SendError
from bellorah.phone import normalize_phone

Enqueue = Callable[[str, str], None]
MAX_BODY = 1_000_000
log = logging.getLogger(__name__)
router = APIRouter()


class ConnectionIn(BaseModel):
    """Informada manualmente até existir o cadastro incorporado da Meta."""

    phone_number_id: Annotated[str, StringConstraints(pattern=r"^\d{5,30}$")]
    access_token: Annotated[str, StringConstraints(min_length=10, max_length=1000)]


@router.put("/whatsapp/connection", status_code=status.HTTP_204_NO_CONTENT)
def connect(data: ConnectionIn, identity: Owner, engine: Db, request: Request) -> None:
    settings = request.app.state.settings
    if not (settings.encryption_key and settings.whatsapp_api_version):
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "WhatsApp não configurado.")
    try:
        request.app.state.meta.check_number(data.phone_number_id, data.access_token)
    except SendError:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "A Meta recusou o número ou o token."
        ) from None
    token = Fernet(settings.encryption_key).encrypt(data.access_token.encode()).decode()
    try:
        with tenant(engine, identity.company_id) as connection:
            connection.execute(
                text("""
                    insert into whatsapp_connections (company_id, phone_number_id, access_token)
                    values (:company, :number, :token)
                    on conflict (company_id) do update
                        set phone_number_id = :number, access_token = :token
                """),
                {"company": identity.company_id, "number": data.phone_number_id, "token": token},
            )
    except IntegrityError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Número já vinculado.") from None


@router.get("/whatsapp/connection")
def connection_status(identity: Owner, engine: Db) -> dict[str, str | None]:
    with tenant(engine, identity.company_id) as connection:
        number = connection.execute(
            text("select phone_number_id from whatsapp_connections")
        ).scalar_one_or_none()
    return {"phone_number_id": number}


@router.get("/webhooks/whatsapp")
def verify(
    request: Request,
    mode: Annotated[str, Query(alias="hub.mode")],
    token: Annotated[str, Query(alias="hub.verify_token")],
    challenge: Annotated[str, Query(alias="hub.challenge")],
) -> Response:
    expected = request.app.state.settings.whatsapp_verify_token
    if not expected or mode != "subscribe" or not hmac.compare_digest(token, expected):
        raise HTTPException(status.HTTP_403_FORBIDDEN)
    return Response(challenge, media_type="text/plain")


def _reply(message: dict[str, Any]) -> tuple[str | None, str | None]:
    kind = message.get("type")
    if kind == "text":
        return None, message["text"]["body"][:1000]
    if kind == "button":
        return message["button"]["payload"], None
    if kind == "interactive":
        interactive = message["interactive"]
        return interactive.get(interactive.get("type"), {}).get("id"), None
    return None, None


def _store(engine: Engine, payload: dict[str, Any]) -> set[tuple[str, str]]:
    """Grava as mensagens novas e devolve as conversas a processar."""
    new: set[tuple[str, str]] = set()
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            number = value.get("metadata", {}).get("phone_number_id")
            with engine.connect() as connection:
                company_id = connection.execute(
                    text("select auth_company_by_number(:number)"), {"number": number}
                ).scalar_one()
            if company_id is None:
                continue
            with tenant(engine, company_id) as connection:
                for message in value.get("messages", []):
                    phone = normalize_phone(message["from"])
                    reply_id, body = _reply(message)
                    inserted = connection.execute(
                        text("""
                            insert into inbound_messages
                                (company_id, wamid, phone, reply_id, body, media_id)
                            values (:company, :wamid, :phone, :reply, :body, :media)
                            on conflict (company_id, wamid) do nothing
                        """),
                        {
                            "company": company_id,
                            "wamid": message["id"],
                            "phone": phone,
                            "reply": reply_id,
                            "body": body,
                            "media": message["audio"]["id"]
                            if message.get("type") == "audio"
                            else None,
                        },
                    )
                    if inserted.rowcount:
                        new.add((str(company_id), phone))
                # Coexistência: a equipe respondeu pelo celular, o automático pausa (RF30).
                for echo in value.get("message_echoes", []):
                    connection.execute(
                        text("""
                            insert into conversations (company_id, phone, paused_until)
                            values (:company, :phone, :until)
                            on conflict (company_id, phone) do update set paused_until = :until
                        """),
                        {
                            "company": company_id,
                            "phone": normalize_phone(echo["to"]),
                            "until": datetime.now(UTC) + PAUSE,
                        },
                    )
    return new


@router.post("/webhooks/whatsapp")
async def receive(request: Request) -> Response:
    secret = request.app.state.settings.whatsapp_app_secret
    if not secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE)
    if int(request.headers.get("content-length", 0)) > MAX_BODY:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE)
    body = await request.body()
    if len(body) > MAX_BODY:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE)
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(request.headers.get("x-hub-signature-256", ""), expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED)
    try:
        conversations = await run_in_threadpool(_store, request.app.state.engine, json.loads(body))
    except (KeyError, TypeError, AttributeError, ValueError):
        log.warning("Webhook em formato inesperado")
        return Response(status_code=status.HTTP_200_OK)
    for company_id, phone in conversations:
        try:
            await run_in_threadpool(request.app.state.enqueue, company_id, phone)
        except Exception:  # a varredura do worker recupera
            log.exception("Fila indisponível")
    return Response(status_code=status.HTTP_200_OK)
