# 0007 — Estado da conversa

Data: 25/12/2026 · Status: aceita

## Contexto
A conversa e a confirmação pendente precisam sobreviver a falhas. Requisitos: RF18 e RF33.

## Opções
1. PostgreSQL.
2. Redis.

## Decisão
Guardar no PostgreSQL.

## Consequências
- O estado muda na mesma transação do agendamento.
- Mensagens repetidas são ignoradas pelo identificador da Meta.
- As mensagens de um mesmo cliente são processadas uma de cada vez.
- A confirmação em `backend/`, hoje em memória, passa a usar o banco.
