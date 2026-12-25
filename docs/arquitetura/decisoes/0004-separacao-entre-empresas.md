# 0004 — Separação entre empresas

Data: 25/12/2026 · Status: aceita

## Contexto
Uma empresa não pode ler nem alterar dados de outra. Requisitos: RF03.

## Opções
1. Coluna `company_id` com Row Level Security.
2. Um schema por empresa.
3. Um banco por empresa.

## Decisão
Um banco só, com `company_id` e Row Level Security no PostgreSQL.

## Consequências
- A aplicação usa um usuário do banco que não é dono das tabelas e define a empresa em cada transação.
- O webhook descobre a empresa pelo identificador do número na Meta, em consulta restrita a isso.
- Cada recurso novo tem teste de acesso cruzado.
- Duas funções de consulta atravessam empresas, só para login e sessão, antes de se saber quem está entrando.
- A aplicação se recusa a subir com um usuário do banco que ignore a proteção.
