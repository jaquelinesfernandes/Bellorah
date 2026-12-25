# 0010 — Ambientes e operação

Data: 25/12/2026 · Status: aceita

## Contexto
Como desenvolver, publicar e operar. Requisitos: requisitos não funcionais.

## Opções
1. Docker Compose local, Railway e GitHub Actions.

## Decisão
Docker Compose local com PostgreSQL e Redis; ambientes de teste e produção no Railway; CI no GitHub Actions com lint, testes em PostgreSQL real e verificação de dependências.

## Consequências
- Teste e produção usam números de WhatsApp separados.
- Backup diário fora do Railway, com teste de restauração.
- Logs sem dados pessoais e alertas de WhatsApp desconectado e de lembrete com falha.
