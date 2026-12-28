"""O dono liga ou desliga o assistente (RF37)."""

from fastapi import APIRouter, Request
from pydantic import BaseModel
from sqlalchemy import text

from bellorah.accounts.routes import Db, Owner
from bellorah.db import tenant

router = APIRouter()


class AssistantIn(BaseModel):
    enabled: bool


class AssistantOut(AssistantIn):
    available: bool  # o servidor tem a chave da IA


def _out(request: Request, enabled: bool) -> AssistantOut:
    available = bool(request.app.state.settings.anthropic_api_key)
    return AssistantOut(enabled=enabled, available=available)


@router.get("/assistant")
def status(identity: Owner, engine: Db, request: Request) -> AssistantOut:
    with tenant(engine, identity.company_id) as connection:
        enabled = connection.execute(text("select ai_enabled from companies")).scalar_one()
    return _out(request, enabled)


@router.put("/assistant")
def update(data: AssistantIn, identity: Owner, engine: Db, request: Request) -> AssistantOut:
    with tenant(engine, identity.company_id) as connection:
        connection.execute(text("update companies set ai_enabled = :on"), {"on": data.enabled})
    return _out(request, data.enabled)
