# 0003 — Cloud API da Meta sem intermediário

Data: 25/12/2026 · Status: aceita

## Contexto
Como ligar o backend à Meta. Requisitos: RF13 a RF24.

## Opções
1. Cloud API direta.
2. Evolution API em modo Cloud API.

## Decisão
Chamar a Cloud API diretamente, atrás de uma interface própria.

## Consequências
- Um serviço a menos para operar.
- A integração é escrita por nós.
- Continua em aberto se a JSTECH será Tech Provider ou usará um parceiro homologado; o parceiro entraria atrás da mesma interface.
