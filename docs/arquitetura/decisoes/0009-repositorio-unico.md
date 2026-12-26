# 0009 — Repositório único

Data: 25/12/2026 · Status: aceita

## Contexto
Como organizar o código do backend, do painel e da documentação. Requisitos: mudança de escopo acompanha o código.

## Opções
1. Um repositório com `backend/`, `web/` e `docs/`.
2. Repositórios separados.

## Decisão
Repositório único.

## Consequências
- API, tela e documentação mudam no mesmo pull request.
- O CI precisa separar o que rodar.
