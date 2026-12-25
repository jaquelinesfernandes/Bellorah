from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine, text

from bellorah.accounts.routes import router
from bellorah.config import Settings
from bellorah.db import assert_rls_applies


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
    app.include_router(router)

    @app.get("/health")
    def health() -> dict[str, str]:
        with engine.connect() as connection:
            connection.execute(text("select 1"))
        return {"status": "ok"}

    return app
