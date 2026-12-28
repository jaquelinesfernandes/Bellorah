# Backend

API em FastAPI com PostgreSQL. O WhatsApp, a IA, a transcrição e o Pix foram testados só com substitutos.

| Módulo | Requisito |
|---|---|
| `bellorah.accounts` | RF01 a RF04: cadastro, login e perfis |
| `bellorah.db` | RF03: separação entre empresas ([decisão 0004](../docs/arquitetura/decisoes/0004-separacao-entre-empresas.md)) |
| `bellorah.catalog` | RF05 a RF07: serviços, profissionais, jornadas e bloqueios |
| `bellorah.scheduling` | RF08 a RF12: horários livres e agendamentos ([decisão 0006](../docs/arquitetura/decisoes/0006-agenda-sem-conflito.md)) |
| `bellorah.conversation` | RF14 a RF19, RF26 e RF33: conversa por botões e confirmação |
| `bellorah.conversation.waitlist` | RF27 a RF29: fila de vagas |
| `bellorah.messaging` | RF13, RF20 a RF24: conexão, webhook, envios e lembretes |
| `bellorah.booking` | RF42: agendamento pelo link público ([decisão 0014](../docs/arquitetura/decisoes/0014-agendamento-por-link.md)) |
| `bellorah.assistant` | RF31 a RF37: IA com texto e áudio ([chaves](../docs/configurar-ia-e-pix.md)) |
| `bellorah.payments` | RF38: sinal por Pix |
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

Para o WhatsApp, preencha as variáveis dele no `.env` e rode também o worker e o agendador (um só):

```sh
uv run --env-file .env celery -A bellorah.worker:celery worker --pool=solo
uv run --env-file .env celery -A bellorah.worker:celery beat
```

A documentação das rotas fica em `http://127.0.0.1:8000/docs`.

## Dados de demonstração

Com o banco migrado, escolha uma senha de 10 caracteres ou mais:

```sh
DEMO_PASSWORD='sua-senha' uv run --env-file .env python -m bellorah.demo
```

Cria um salão fictício com equipe, serviços, agenda e fila, e entra com `demo@studio.example.com` (mude com `DEMO_EMAIL`). Não vincule um WhatsApp real a ele.

## Verificar

```sh
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Os testes usam o banco `bellorah_test` e apagam os dados dele.

## Modelos de mensagem a aprovar na Meta

Idioma `pt_BR`. Variáveis: 1 nome do cliente, 2 serviço, 3 negócio, 4 data e hora.

| Nome | Texto sugerido | Botões |
|---|---|---|
| `lembrete_agendamento` | Oi, {{1}}! Lembrete: {{2}} na {{3}}, {{4}}. | Confirmar, Remarcar, Cancelar |
| `confirmacao_agendamento` | Oi, {{1}}! {{2}} na {{3}} marcado para {{4}}. | Nenhum |
| `aviso_alteracao` | Oi, {{1}}! Seu horário de {{2}} na {{3}} mudou para {{4}}. | Nenhum |
| `aviso_cancelamento` | Oi, {{1}}! Seu horário de {{2}} na {{3}}, {{4}}, foi cancelado. | Nenhum |
| `vaga_liberada` | Oi, {{1}}! Vagou um horário de {{2}} na {{3}}: {{4}}. Quer ficar com ele? | Quero, Não quero |

## Antes de publicar

- Testar com um número real da Meta, inclusive os avisos de resposta pelo celular (coexistência).
- Ainda falta o cadastro incorporado da Meta.
- Confirmar a categoria de `vaga_liberada`: se a Meta a tratar como marketing, cada oferta custa mais.

- O profissional só consulta a própria agenda e marca "Realizado" ou "Faltou"; agendar, remarcar e cancelar são do dono.
- A recuperação de senha e o convite da equipe precisam de um serviço de e-mail (SMTP) no ambiente.
- O limite por endereço IP vem desligado. Na publicação, ponha um proxy que escreva `X-Forwarded-For` na frente do painel e use `CLIENT_IP_BEHIND_PROXY=true`. Sem o proxy, não ligue: o cabeçalho pode ser forjado.
- O papel `bellorah_app` precisa ser criado no banco de cada ambiente, com senha própria, antes das migrações.
