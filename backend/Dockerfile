# API, worker e agendador usam esta mesma imagem; muda só o comando.
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.11 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY alembic.ini ./
COPY migrations ./migrations
COPY src ./src
RUN uv sync --frozen --no-dev

RUN useradd --system app
USER app
# HOST vazio escuta em IPv4 e IPv6 (rede privada do Railway).
CMD ["sh", "-c", "exec uvicorn --factory bellorah.main:create_app --host \"${HOST-}\" --port \"${PORT:-8000}\""]
