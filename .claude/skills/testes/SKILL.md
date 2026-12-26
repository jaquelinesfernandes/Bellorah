---
name: testes
description: "Use ao escrever ou revisar testes do Bellorah: unidade, integração e ponta a ponta, em especial agenda, WhatsApp e isolamento entre empresas."
---

# Testes

## Ferramentas sugeridas
pytest (API e worker), Vitest (web), Playwright (ponta a ponta).

## Prioridades
1. Cálculo de horários livres: bordas, intervalos, folgas, bloqueios, fuso.
2. Concorrência: dois pedidos para o mesmo horário.
3. Isolamento entre empresas.
4. Conversa no WhatsApp: opção inválida, abandono, mensagem duplicada ou fora de ordem.
5. Lembretes: sem duplicidade, nada para horário cancelado.
6. Fila de vagas: várias pessoas aceitando a mesma vaga.

## Regras
- Os critérios de aceite do PRD viram testes.
- Integração com PostgreSQL real, não SQLite.
- WhatsApp substituído por um dublê; nunca envie mensagem real em teste.
- Relógio controlado nos testes de data.
- Correção de bug começa com um teste que falha.
