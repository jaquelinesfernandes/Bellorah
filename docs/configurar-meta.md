# Configurar a Meta (WhatsApp) no ambiente local

v0.1 · 28/12/2026 · Status: **ambiente local preparado; nada configurado na Meta**

Objetivo: conversar com o Bellorah pelo WhatsApp usando o **número de teste** da Meta, com tudo rodando no computador.

Os nomes dos menus da Meta mudam. Os passos marcados com **(conferir)** não foram confirmados na documentação oficial.

## Já está pronto

No `backend/.env`, que não vai para o repositório:

- `WHATSAPP_VERIFY_TOKEN` e `ENCRYPTION_KEY` gerados;
- `WHATSAPP_API_VERSION=v27.0`.

Falta somente `WHATSAPP_APP_SECRET`, que vem da Meta.

## 1. Ligar o ambiente

Na raiz do repositório:

```sh
docker compose up -d --wait
```

Depois, um terminal para cada comando:

```sh
# em backend/
uv run --env-file .env uvicorn --factory bellorah.main:create_app --port 8010
uv run --env-file .env celery -A bellorah.worker:celery worker --pool=solo
uv run --env-file .env celery -A bellorah.worker:celery beat

# em web/ (PowerShell)
$env:API_URL="http://127.0.0.1:8010"; npm run dev -- -p 3001
```

Rode **um só** `beat`, para não repetir lembretes.

## 2. Criar o salão de teste

Em http://127.0.0.1:3001/cadastrar, crie uma conta nova e cadastre ao menos um serviço, um profissional, os serviços dele e a jornada.

Não vincule o WhatsApp a um salão de demonstração: os telefones dele são inventados e podem pertencer a alguém.

## 3. Criar o app na Meta

1. Em https://developers.facebook.com/apps, clique em **Create App**.
2. Escolha o caso de uso **Connect with customers through WhatsApp** e o portfólio da empresa.
3. Abra **API Setup** (botão **Start using the API**) e crie ou escolha a conta do WhatsApp Business.
4. Anote o **identificador do número de teste** (Phone number ID) e o **identificador da conta** (WABA ID).
5. Clique em **Generate access token**. Esse token é temporário e expira em poucas horas.
6. No campo **To**, adicione o seu celular como destinatário e confirme o código recebido **(conferir)**. O número de teste só envia para destinatários cadastrados.

## 4. Copiar o App Secret

Em **App settings > Basic**, copie o **App secret** **(conferir)** e cole em `backend/.env`:

```
WHATSAPP_APP_SECRET=cole-aqui
```

Reinicie a API, o worker e o agendador. Nunca grave esse valor no repositório nem o envie por mensagem.

## 5. Abrir o túnel

A Meta precisa de um endereço público com HTTPS. Na raiz do repositório:

```sh
ngrok http 8010 --traffic-policy-file docs/ngrok-webhook.yml
```

O arquivo deixa acessível somente o webhook. O painel e o restante da API continuam fechados. Testado em 28/12/2026: `/health` responde **404** e a verificação do webhook responde. Para conferir de novo, abra `https://SEU-ENDERECO/health`.

## 6. Configurar o webhook

Em **Use cases > Customize > Configuration** (ou **WhatsApp > Configuration**):

1. **Callback URL:** `https://SEU-ENDERECO/webhooks/whatsapp`
2. **Verify token:** o valor de `WHATSAPP_VERIFY_TOKEN` do `backend/.env`
3. Clique em **Verify and save**.
4. Na lista de campos, assine **messages**.

Depois, inscreva o app na conta do WhatsApp **(conferir)**. Sem isso, a verificação pode passar e as mensagens não chegarem.

```sh
curl -X POST "https://graph.facebook.com/v27.0/WABA_ID/subscribed_apps" -H "Authorization: Bearer TOKEN"
```

A documentação avisa que alguns eventos não são enviados com o app em modo de desenvolvimento. Se nada chegar, mude o app para **Live**.

## 7. Vincular o número no painel

Entre com o salão de teste, abra **WhatsApp** e informe o identificador do número e o token. O painel consulta a Meta antes de gravar.

Com o token temporário, repita este passo quando ele expirar.

## 8. Testar a conversa

Do seu celular, mande "oi" para o número de teste. Confira:

- [ ] o menu chega;
- [ ] agendar cria o horário no painel;
- [ ] remarcar e cancelar funcionam;
- [ ] "falar com atendente" pausa o automático;
- [ ] PARAR e VOLTAR funcionam.

## 9. Modelos de mensagem

Lembretes, avisos e ofertas de vaga exigem modelos aprovados. A conversa do passo 8 funciona sem eles.

No **WhatsApp Manager > Message templates**, crie com categoria **Utility** e idioma **Português (BR)**. Variáveis: 1 nome do cliente, 2 serviço, 3 salão, 4 data e hora. Os nomes e a ordem dos botões precisam ser exatamente estes.

| Nome | Texto | Botões de resposta rápida |
|---|---|---|
| `lembrete_agendamento` | Oi, {{1}}! Lembrete: {{2}} na {{3}}, {{4}}. Até lá! | Confirmar, Remarcar, Cancelar |
| `confirmacao_agendamento` | Oi, {{1}}! {{2}} na {{3}} marcado para {{4}}. Até lá! | nenhum |
| `aviso_alteracao` | Oi, {{1}}! Seu horário de {{2}} na {{3}} mudou para {{4}}. Até lá! | nenhum |
| `aviso_cancelamento` | Oi, {{1}}! Seu horário de {{2}} na {{3}}, {{4}}, foi cancelado. | nenhum |
| `vaga_liberada` | Oi, {{1}}! Vagou um horário de {{2}} na {{3}}: {{4}}. Quer ficar com ele? | Quero, Não quero |

A análise pode levar até 24 horas. Se a Meta classificar `vaga_liberada` como marketing, cada oferta custa mais.

## 10. Token permanente

Quando o teste passar, troque o token temporário:

1. Em https://business.facebook.com/settings, abra **System users** e crie um usuário.
2. Em **Assign assets**, dê controle total do app e da conta do WhatsApp.
3. Em **Generate token**, marque `business_management`, `whatsapp_business_management` e `whatsapp_business_messaging`.
4. Vincule o novo token no painel (passo 7).

## Se algo falhar

| Sintoma | O que conferir |
|---|---|
| A Meta não verifica o webhook | Túnel ligado, caminho `/webhooks/whatsapp` e verify token igual |
| Webhook responde 503 | `WHATSAPP_APP_SECRET` vazio ou API não reiniciada |
| Webhook responde 401 | App Secret errado |
| Nada chega | Campo `messages` assinado, inscrição do passo 6 e app em Live |
| Chega e não responde | Worker ligado e número vinculado no painel |
| Painel recusa o número | Identificador errado ou token expirado |

## Depois

- **Pré-produção na VPS:** a fazer. Troca o Railway da [decisão 0010](arquitetura/decisoes/0010-ambientes-e-operacao.md), que precisa de uma nova decisão.
- **Clientes reais:** exigem a JSTECH como Tech Provider ([decisão 0013](arquitetura/decisoes/0013-tech-provider.md)).

Fontes: [primeiros passos](https://developers.facebook.com/documentation/business-messaging/whatsapp/get-started) da Cloud API e o [histórico de versões](https://developers.facebook.com/docs/graph-api/changelog) da Graph API, consultados em 28/12/2026.
