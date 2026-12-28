from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text

from bellorah.accounts.routes import router as accounts
from bellorah.assistant.routes import router as assistant
from bellorah.booking.routes import router as booking
from bellorah.catalog.routes import router as catalog
from bellorah.config import Settings
from bellorah.db import assert_rls_applies
from bellorah.mailer import Mailer
from bellorah.messaging.client import MetaClient
from bellorah.messaging.routes import Enqueue
from bellorah.messaging.routes import router as whatsapp
from bellorah.payments.mercadopago import PaymentError
from bellorah.payments.routes import router as payments_router
from bellorah.payments.service import Payments
from bellorah.scheduling import service as scheduling_errors
from bellorah.scheduling.routes import router as scheduling


def _celery_enqueue(company_id: str, phone: str) -> None:
    from bellorah.worker import process_conversation

    process_conversation.delay(company_id, phone)


def create_app(
    settings: Settings | None = None,
    meta: MetaClient | None = None,
    enqueue: Enqueue | None = None,
    mailer: Mailer | None = None,
    payments: Payments | None = None,
) -> FastAPI:
    settings = settings or Settings()
    # hide_parameters: e-mails e telefones não vão para os logs de erro.
    engine = create_engine(settings.database_url, pool_pre_ping=True, hide_parameters=True)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        assert_rls_applies(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Bellorah", lifespan=lifespan)
    app.state.engine = engine
    app.state.settings = settings
    app.state.mailer = mailer or Mailer(settings)
    app.state.payments = payments or Payments(settings)
    app.state.meta = meta or MetaClient(settings.whatsapp_api_version)
    # Sem Redis, as mensagens esperam a varredura do worker.
    app.state.enqueue = enqueue or (_celery_enqueue if settings.redis_url else lambda *_: None)
    for router in (accounts, assistant, booking, catalog, payments_router, scheduling, whatsapp):
        app.include_router(router)

    errors = {
        scheduling_errors.NotFound: (404, None),
        scheduling_errors.Unavailable: (409, "Horário indisponível."),
        scheduling_errors.NotAllowed: (409, None),
        PaymentError: (502, "Não foi possível gerar o Pix. Tente de novo."),
    }
    for error, (code, message) in errors.items():

        def handler(_: Request, exc: Exception, code: int = code, message: str | None = message):
            return JSONResponse({"detail": message or str(exc)}, status_code=code)

        app.add_exception_handler(error, handler)

    @app.get("/health")
    def health() -> dict[str, str]:
        with engine.connect() as connection:
            connection.execute(text("select 1"))
        return {"status": "ok"}

    return app
