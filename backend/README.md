# Backend

API em FastAPI com PostgreSQL. Ainda não há WhatsApp, painel nem IA ligados.

| Módulo | Requisito |
|---|---|
| `bellorah.accounts` | RF01 a RF04: cadastro, login e perfis |
| `bellorah.db` | RF03: separação entre empresas ([decisão 0004](../docs/arquitetura/decisoes/0004-separacao-entre-empresas.md)) |
| `bellorah.catalog` | RF05 a RF07: serviços, profissionais, jornadas e bloqueios |
| `bellorah.scheduling` | RF08 a RF12: horários livres e agendamentos ([decisão 0006](../docs/arquitetura/decisoes/0006-agenda-sem-conflito.md)) |
| `bellorah.confirmation` | RF33: nada muda na agenda sem confirmação do cliente |
| `bellorah.recurrence` | RF39: datas do agendamento recorrente |

## Rodar no computador

Na raiz do repositório:

```sh
docker compose up -d --wait
```

Em `backend/`, copie `.env.example` para `.env` e preencha com as senhas de desenvolvimento do `docker-compose.yml` e de `db/init.sql`, com `COOKIE_SECURE=false`. Depois:

```sh
uv run --env-file .env alembic upgrade head
uv run uvicorn --factory bellorah.main:create_app --reload
```

A documentação das rotas fica em `http://127.0.0.1:8000/docs`.

## Verificar

```sh
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Os testes usam o banco `bellorah_test` e apagam os dados dele.

## Antes de publicar

- A agenda só é acessível ao dono: falta vincular o login ao profissional (RF04).
- Excluir os dados de um cliente, a pedido, ainda não existe (LGPD).
- Recuperação de senha (parte do RF02) ainda não existe: depende de um serviço de e-mail.
- O limite de tentativas é por e-mail. Falta limite por endereço IP no login e no cadastro.
- O papel `bellorah_app` precisa ser criado no banco de cada ambiente, com senha própria, antes das migrações.
