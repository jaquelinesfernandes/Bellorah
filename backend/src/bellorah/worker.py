"""Celery. Rode um worker e **um só** agendador (beat), para não duplicar lembretes."""

from functools import cache
from uuid import UUID

from celery import Celery
from sqlalchemy import create_engine

from bellorah import jobs
from bellorah.config import Settings
from bellorah.db import assert_rls_applies
from bellorah.messaging.client import MetaClient

settings = Settings()
celery = Celery("bellorah", broker=settings.redis_url)
celery.conf.update(
    task_ignore_result=True,
    beat_schedule={"sweep": {"task": "bellorah.sweep", "schedule": 60.0}},
)


@cache
def _resources():
    engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True)
    assert_rls_applies(engine)
    return engine, MetaClient(settings.whatsapp_api_version)


@celery.task(name="bellorah.process_conversation")
def process_conversation(company_id: str, phone: str) -> None:
    engine, meta = _resources()
    jobs.handle_conversation(engine, meta, settings, UUID(company_id), phone)


@celery.task(name="bellorah.sweep")
def sweep() -> None:
    engine, meta = _resources()
    jobs.sweep(engine, meta, settings)
