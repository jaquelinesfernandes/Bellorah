from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import create_engine, text

from bellorah.accounts.routes import router as accounts
from bellorah.catalog.routes import router as catalog
from bellorah.config import Settings
from bellorah.db import assert_rls_applies
from bellorah.scheduling import service as scheduling_errors
from bellorah.scheduling.routes import router as scheduling


def create_app(settings: Settings | None = None) -> FastAPI:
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
    for router in (accounts, catalog, scheduling):
        app.include_router(router)

    errors = {
        scheduling_errors.NotFound: (404, None),
        scheduling_errors.Unavailable: (409, "Horário indisponível."),
        scheduling_errors.NotAllowed: (409, None),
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
