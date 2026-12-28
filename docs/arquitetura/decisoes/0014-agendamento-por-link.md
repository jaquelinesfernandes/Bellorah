# 0014 — Agendamento por link público

Data: 28/12/2026 · Status: aceita

## Contexto
A cliente só conseguia marcar pelo WhatsApp, que depende da aprovação da Meta (RF42).

## Opções
1. Página pública por salão, sem login.
2. Login da cliente por código.
3. Só WhatsApp.

## Decisão
Página pública em `/agendar/{endereço}`, escolhido pelo dono e desligada por padrão.

## Consequências
- Nome e telefone não são verificados: há limites por telefone e por salão, e um campo invisível contra robôs.
- Um abuso pode esgotar o limite por hora do salão. O limite por endereço IP só vale atrás de um proxy que escreva `X-Forwarded-For`, a ligar na VPS com `CLIENT_IP_BEHIND_PROXY=true`.
- A página não mostra dados de clientes e não troca o nome de quem já é cadastrado.
