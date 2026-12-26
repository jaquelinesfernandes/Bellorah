# 0005 — Login e perfis

Data: 25/12/2026 · Status: aceita

## Contexto
O painel precisa de acesso do dono e do profissional. Requisitos: RF02 e RF04.

## Opções
1. Sessão própria em cookie, com senha em Argon2.
2. Serviço externo de autenticação.
3. Token JWT sem estado.

## Decisão
Sessão própria em cookie, revogável, com senha em Argon2.

## Consequências
- Sem custo por usuário.
- Recuperação de senha e proteção contra força bruta são nossas.
- O cliente final não tem login: é identificado pelo telefone.
