# 0001 — WhatsApp pela API oficial da Meta

Data: 24/12/2026 · Status: aceita

## Contexto
O plano inicial previa a Evolution API. No modo não oficial (Baileys), ela contraria os termos do WhatsApp e expõe o número do negócio a banimento.

## Opções
1. Cloud API oficial da Meta.
2. Conexão não oficial por QR code.

## Decisão
Usar somente a API oficial da Meta.

## Consequências
- Cobrança por mensagem, com 1.000 mensagens de serviço grátis por número ao mês.
- Modelos de mensagem precisam de aprovação.
- Cada negócio precisa de conta empresarial na Meta e forma de pagamento.
- A JSTECH precisa ser Tech Provider ou usar um intermediário homologado.
- Integração direta, sem Evolution API ([decisão 0003](0003-cloud-api-direta.md)).
