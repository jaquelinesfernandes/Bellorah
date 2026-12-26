# 0006 — Agenda sem conflito

Data: 25/12/2026 · Status: aceita

## Contexto
Pedidos simultâneos não podem ocupar o mesmo horário do profissional. Requisitos: RF09 e RF28.

## Opções
1. Restrição de exclusão no PostgreSQL.
2. Trava na agenda do profissional antes de gravar.
3. Trava no Redis.

## Decisão
Restrição de exclusão com `btree_gist` sobre profissional e intervalo, ignorando cancelados.

## Consequências
- O banco recusa a sobreposição, qualquer que seja o caminho de gravação.
- Na fila de vagas, o primeiro que gravar fica com o horário.
- Prende o projeto ao PostgreSQL.
