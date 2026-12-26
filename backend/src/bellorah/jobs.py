"""Trabalhos do worker, sem dependência do Celery para poderem ser testados."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Engine, text

from bellorah.config import Settings
from bellorah.conversation import waitlist
from bellorah.conversation.processor import process
from bellorah.db import tenant
from bellorah.messaging import outbox
from bellorah.messaging.client import MetaClient


def handle_conversation(
    engine: Engine,
    meta: MetaClient,
    settings: Settings,
    company_id: UUID,
    phone: str,
    now: datetime | None = None,
) -> None:
    now = now or datetime.now(UTC)
    process(engine, company_id, phone, now)
    with tenant(engine, company_id) as connection:
        waitlist.offer(connection, company_id, now)
    outbox.deliver(engine, company_id, meta, settings.encryption_key, now)


def sweep(
    engine: Engine, meta: MetaClient, settings: Settings, now: datetime | None = None
) -> None:
    """A cada minuto: retoma conversas, cria lembretes e envia o que está pendente."""
    now = now or datetime.now(UTC)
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
            process(engine, company_id, phone, now)
        with tenant(engine, company_id) as connection:
            waitlist.offer(connection, company_id, now)
        outbox.deliver(engine, company_id, meta, settings.encryption_key, now)
