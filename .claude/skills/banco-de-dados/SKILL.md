---
name: banco-de-dados
description: "Use ao modelar tabelas, escrever migrações, consultas ou índices PostgreSQL do Bellorah, ou mexer com isolamento entre empresas."
---

# Banco de dados

## Regras
- Toda tabela de dados de negócio tem `empresa_id` obrigatório (a estratégia de isolamento final será registrada em `docs/arquitetura/decisoes/`).
- Toda consulta filtra pela empresa do usuário autenticado, nunca por um valor vindo do cliente.
- Conflito de horário é impedido no banco (restrição de exclusão ou trava), não só na aplicação.
- Datas em `timestamptz`; dinheiro em `numeric` ou centavos inteiros.
- Chaves estrangeiras, `not null` e `check` declarados.

## Migrações
- Toda mudança de schema via migração versionada e reversível quando possível.
- Mudança destrutiva em duas etapas: parar de usar, depois remover. Peça confirmação antes.

## Desempenho e dados pessoais
- Índices começam por `empresa_id` nas consultas por empresa; confirme com `EXPLAIN ANALYZE`.
- Colete o mínimo de dados pessoais e preveja exclusão ou anonimização.
