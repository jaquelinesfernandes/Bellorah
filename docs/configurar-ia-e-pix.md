# Chaves da IA e do Pix

v0.1 · 28/12/2026 · Status: **código pronto e testado com substitutos; nenhum serviço real chamado**

## Assistente de IA (texto e áudio)

No `backend/.env`:

```
ANTHROPIC_API_KEY=
GROQ_API_KEY=
```

- A chave da Anthropic é criada em https://platform.claude.com. A da Groq, em https://console.groq.com.
- Reinicie a API, o worker e o agendador.
- No painel, em **Dados do salão**, ligue o assistente.
- A conversa é pelo WhatsApp: configure antes a [Meta](configurar-meta.md).

Antes de usar com clientes:

- medir o acerto do modelo em português ([decisão 0002](arquitetura/decisoes/0002-assistente-de-ia.md)) e da transcrição ([0011](arquitetura/decisoes/0011-transcricao-de-audio.md));
- o texto vai para a Anthropic e o áudio para a Groq: informar as clientes e conferir os contratos de tratamento de dados (LGPD);
- o áudio não é gravado; as últimas mensagens da conversa ficam guardadas para dar contexto.

## Sinal por Pix

1. Em https://www.mercadopago.com.br/developers, crie uma aplicação e copie o token de acesso **de teste**.
2. No painel, em **Dados do salão**, informe o percentual e o token.
3. Faça um agendamento pelo link e confira se o código Pix aparece.

Conferir nesse teste:

- o Mercado Pago exige o e-mail de quem paga, e a cliente informa só o telefone. O Bellorah envia um e-mail substituto com o domínio de `PIX_PAYER_DOMAIN`. O padrão é fictício: se for recusado, use um domínio da empresa;
- o pagamento aprovado aparece como "Sinal pago" na agenda em até um minuto, com o agendador ligado.

## Recuperação de senha

No computador, os e-mails caem em http://127.0.0.1:58025. Em outro ambiente, preencha `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `EMAIL_FROM` e `PUBLIC_URL`.
