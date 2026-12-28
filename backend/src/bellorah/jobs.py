"""Trabalhos do worker, sem dependência do Celery para poderem ser testados."""

from datetime import UTC, datetime
from uuid import UUID

from cryptography.fernet import Fernet
from sqlalchemy import Engine, text

from bellorah.assistant import factory
from bellorah.config import Settings
from bellorah.conversation import waitlist
from bellorah.conversation.processor import Download, process
from bellorah.db import tenant
from bellorah.messaging import outbox
from bellorah.messaging.client import MetaClient
from bellorah.payments.service import Payments


def _media(engine: Engine, company_id: UUID, meta: MetaClient, settings: Settings) -> Download:
    """Baixa um áudio com o token do próprio salão."""

    def download(media_id: str) -> tuple[bytes, str]:
        with tenant(engine, company_id) as connection:
            token = connection.execute(
                text("select access_token from whatsapp_connections")
            ).scalar_one()
        plain = Fernet(settings.encryption_key).decrypt(token.encode()).decode()
        return meta.download_media(media_id, plain)

    return download


def handle_conversation(
    engine: Engine,
    meta: MetaClient,
    settings: Settings,
    company_id: UUID,
    phone: str,
    now: datetime | None = None,
    ai: factory.Ai | None = None,
    payments: Payments | None = None,
) -> None:
    now = now or datetime.now(UTC)
    ai = ai or factory.build(settings)
    payments = payments or Payments(settings)
    media = _media(engine, company_id, meta, settings)
    process(engine, company_id, phone, now, ai, media, payments)
    with tenant(engine, company_id) as connection:
        waitlist.offer(connection, company_id, now)
    outbox.deliver(engine, company_id, meta, settings.encryption_key, now)


def sweep(
    engine: Engine,
    meta: MetaClient,
    settings: Settings,
    now: datetime | None = None,
    ai: factory.Ai | None = None,
    payments: Payments | None = None,
) -> None:
    """A cada minuto: retoma conversas, cria lembretes e envia o que está pendente."""
    now = now or datetime.now(UTC)
    ai = ai or factory.build(settings)
    payments = payments or Payments(settings)
    with engine.connect() as connection:
        awaiting = connection.execute(text("select companies_awaiting_payment()")).scalars().all()
    for company_id in awaiting:
        payments.settle(engine, company_id, now)
    with engine.connect() as connection:
        companies = connection.execute(text("select connected_companies()")).scalars().all()
    for company_id in companies:
        with tenant(engine, company_id) as connection:
            outbox.schedule_reminders(connection, company_id, now)
            phones = (
                connection.execute(
                    text("select distinct phone from inbound_messages where processed_at is null")
                )
                .scalars()
                .all()
            )
        for phone in phones:
            media = _media(engine, company_id, meta, settings)
            process(engine, company_id, phone, now, ai, media, payments)
        with tenant(engine, company_id) as connection:
            waitlist.offer(connection, company_id, now)
        outbox.deliver(engine, company_id, meta, settings.encryption_key, now)
