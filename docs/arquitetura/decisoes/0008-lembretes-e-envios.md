# 0008 — Lembretes e envios

Data: 25/12/2026 · Status: aceita

## Contexto
Lembretes não podem duplicar nem sair para horário cancelado. Requisitos: RF21 e RF24.

## Opções
1. Tabela de envios pendentes, lida a cada minuto.
2. Tarefa agendada no Celery para o dia do envio.

## Decisão
Tabela de envios pendentes, lida pelo Celery Beat a cada minuto.

## Consequências
- Cancelar um lembrete é mudar uma linha.
- Chave única por agendamento e tipo evita duplicidade.
- O envio pode atrasar até um minuto.
