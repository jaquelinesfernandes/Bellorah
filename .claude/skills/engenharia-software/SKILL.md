---
name: engenharia-software
description: "Use ao escrever, refatorar ou revisar código do Bellorah (Next.js, FastAPI, Celery): padrões, organização, erros e fluxo de trabalho."
---

# Engenharia de software

Leia o requisito em `docs/prd.md` antes de implementar. Se faltar regra de negócio, pergunte.

## Padrões
- Regra de negócio fora de rotas, tarefas e componentes de tela.
- Python: tipagem em funções públicas, Pydantic nas entradas e saídas, ruff para lint e formatação.
- TypeScript: modo estrito, sem `any` sem justificativa.
- Datas sempre com fuso; armazenar em UTC.
- Tarefas Celery idempotentes, com limite de tentativas.
- Erros tratados nas bordas; mensagem clara ao usuário, detalhe técnico no log.

## Fluxo
- Mudanças pequenas, uma finalidade por branch e pull request.
- Commits no padrão Conventional Commits.
- Pronto significa: testes passando, lint limpo e documentação atualizada.
