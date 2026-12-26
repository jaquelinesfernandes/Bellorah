# Publicação no Railway

v0.1 · 26/12/2026 · Status: **preparada, ainda não publicada**

Segue a [decisão 0010](arquitetura/decisoes/0010-ambientes-e-operacao.md). Publique primeiro o ambiente de **teste**; produção é outro ambiente, com senhas, chaves e número de WhatsApp próprios.

As configurações são feitas no painel do Railway. Não há `railway.json`: a documentação do Railway marca esse formato como descontinuado (consulta em 26/12/2026). Os nomes dos menus podem mudar.

## Serviços

Os nomes importam, porque as variáveis se referem a eles.

| Serviço | Origem | Root Directory | Comando de início | Antes de publicar | Healthcheck | Endereço público |
|---|---|---|---|---|---|---|
| `Postgres` | modelo do Railway | | | | | não |
| `Redis` | modelo do Railway | | | | | não |
| `api` | este repositório | `/backend` | o da imagem | `python -m bellorah.release` | `/health` | não |
| `worker` | este repositório | `/backend` | `celery -A bellorah.worker:celery worker --loglevel=warning --concurrency=2` | | | não |
| `beat` | este repositório | `/backend` | `celery -A bellorah.worker:celery beat --loglevel=warning -s /tmp/celerybeat-schedule` | | | não |
| `web` | este repositório | `/web` | o da imagem | | `/entrar` | **sim**, porta 3000 |

`beat` tem **uma só réplica**: duas enviariam lembretes repetidos.

## Variáveis

Gere cada senha e chave uma vez, no seu computador, e cole direto no Railway. Nunca grave no repositório.

```sh
openssl rand -hex 32                                    # APP_DB_PASSWORD
uv run --directory backend python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"   # ENCRYPTION_KEY
```

### `api`

| Variável | Valor |
|---|---|
| `PORT` | `8000` |
| `APP_DB_PASSWORD` | a senha gerada (só letras e números) |
| `DATABASE_URL` | `postgresql+psycopg://bellorah_app:${{APP_DB_PASSWORD}}@${{Postgres.PGHOST}}:${{Postgres.PGPORT}}/${{Postgres.PGDATABASE}}` |
| `MIGRATION_DATABASE_URL` | `postgresql+psycopg://${{Postgres.PGUSER}}:${{Postgres.PGPASSWORD}}@${{Postgres.PGHOST}}:${{Postgres.PGPORT}}/${{Postgres.PGDATABASE}}` |
| `REDIS_URL` | `${{Redis.REDIS_URL}}` |
| `ENCRYPTION_KEY` | a chave gerada |
| `WHATSAPP_APP_SECRET`, `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_API_VERSION` | do app da Meta; podem ficar vazias no primeiro teste |

Não defina `COOKIE_SECURE`: o padrão, `true`, é o correto com HTTPS.

### `worker` e `beat`

`DATABASE_URL`, `REDIS_URL`, `ENCRYPTION_KEY` e `WHATSAPP_API_VERSION`, por referência (`${{api.DATABASE_URL}}` e assim por diante). Eles não recebem `MIGRATION_DATABASE_URL`.

### `web`

| Variável | Valor |
|---|---|
| `PORT` | `3000` |
| `API_URL` | `http://${{api.RAILWAY_PRIVATE_DOMAIN}}:8000` |

`API_URL` é gravada no build: se mudar, publique o `web` de novo.

## Ordem da primeira publicação

1. Criar o projeto e o ambiente de teste, com `Postgres` e `Redis`.
2. Publicar `api`. O comando anterior à publicação cria o papel `bellorah_app` e aplica as migrações.
3. Publicar `worker`, `beat` e `web`, e gerar o domínio do `web`.
4. Abrir o domínio, criar uma conta e conferir a agenda.
5. Na Meta, apontar o webhook para `https://SEU-DOMINIO/api/webhooks/whatsapp`.

Para publicar só o que passou no CI, ligue a opção de esperar o CI nos serviços ligados ao GitHub.

## Dados de demonstração

Só no ambiente de teste. No terminal do serviço `api`:

```sh
DEMO_PASSWORD='uma senha nova' python -m bellorah.demo
```

Cria o "Studio Demonstração" com equipe, serviços, quatro semanas de agenda e fila. Os telefones são inventados e podem pertencer a alguém: **não vincule um WhatsApp real a esse salão**.

## Voltar atrás

Publique de novo a versão anterior pelo histórico do serviço. As migrações não são desfeitas, então cada migração precisa funcionar também com a versão anterior do código.

## O que falta antes de ter clientes

- **Backup:** ligar o backup do volume do Postgres no Railway (confira se o plano inclui). A decisão 0010 pede também uma cópia diária **fora** do Railway, com teste de restauração: falta escolher onde guardar. Não use artefatos do GitHub, porque o repositório é público.
- **Alertas:** API fora, fila parada, WhatsApp desconectado e lembretes com falha.
- **Logs:** o endereço da verificação do webhook, com o `WHATSAPP_VERIFY_TOKEN`, aparece no log da API.
- **Limite de tentativas por IP** no login e no cadastro.
- **WhatsApp:** testar com um número real da Meta.
- **Custo:** são seis serviços, cobrados por uso além do valor do plano. Acompanhe o primeiro mês.

## Como foi verificado

Em 26/12/2026, em contêineres no computador, com PostgreSQL 16: preparo do banco (duas vezes), API em IPv4 e IPv6, login e webhook assinado pelo painel, worker e agendador. **Nada foi executado no Railway.**
