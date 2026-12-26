# Arquitetura

v0.2 · 25/12/2026 · Status: aprovada

Cada decisão tem um registro em `decisoes/`, com contexto, opções e consequências. Requisitos citados (RF) estão no [PRD](../prd.md).

## 1. Princípios

- **Monólito modular:** um só backend, dividido em módulos. Nada de microsserviços no início.
- **O banco garante o que não pode falhar:** conflito de horário e separação entre empresas.
- **Fornecedores atrás de interfaces:** WhatsApp, IA, transcrição e Pix podem ser trocados.
- **Botões primeiro:** a IA é uma camada a mais, e o sistema funciona sem ela (RF36).

## 2. Visão geral

```mermaid
flowchart LR
    C[Cliente no WhatsApp] <--> M[Meta Cloud API]
    D[Dono no navegador] --> W[Painel Next.js]
    W --> A[API FastAPI]
    M -- webhook --> A
    A --> P[(PostgreSQL)]
    A --> R[(Redis)]
    R --> K[Worker Celery]
    B[Celery Beat] --> R
    K --> P
    K -- envia mensagens --> M
    K -. primeira leva .-> X[IA, transcrição, Pix, Google Agenda]
```

A API recebe o webhook, confere a assinatura, grava o evento e responde logo. O worker processa a conversa e envia a resposta.

## 3. Módulos do backend

| Módulo | Responsabilidade |
|---|---|
| `accounts` | Empresas, usuários, login, perfis |
| `catalog` | Serviços, profissionais, jornadas, bloqueios |
| `scheduling` | Horários livres, agendamentos, fila de vagas, recorrência |
| `conversation` | Estado da conversa, fluxo por botões, confirmação |
| `messaging` | Envio e recebimento pela Meta, modelos, lembretes |
| `assistant` | IA e transcrição (primeira leva) |
| `billing` | Plano e assinatura |

Regra de dependência: `conversation` e `assistant` usam `scheduling`; `scheduling` não conhece WhatsApp nem IA.

## 4. Decisões

| Registro | Decisão |
|---|---|
| [0001](decisoes/0001-whatsapp-api-oficial.md) | WhatsApp pela API oficial da Meta |
| [0002](decisoes/0002-assistente-de-ia.md) | IA apenas propõe; modelo Claude Haiku 5.5 |
| [0003](decisoes/0003-cloud-api-direta.md) | Cloud API da Meta sem intermediário |
| [0004](decisoes/0004-separacao-entre-empresas.md) | Separação entre empresas |
| [0005](decisoes/0005-login-e-perfis.md) | Login e perfis |
| [0006](decisoes/0006-agenda-sem-conflito.md) | Agenda sem conflito |
| [0007](decisoes/0007-estado-da-conversa.md) | Estado da conversa |
| [0008](decisoes/0008-lembretes-e-envios.md) | Lembretes e envios |
| [0009](decisoes/0009-repositorio-unico.md) | Repositório único |
| [0010](decisoes/0010-ambientes-e-operacao.md) | Ambientes e operação |
| [0011](decisoes/0011-transcricao-de-audio.md) | Transcrição com Whisper na Groq |
| [0012](decisoes/0012-pix-do-sinal.md) | Pix do sinal pelo Mercado Pago |
| [0013](decisoes/0013-tech-provider.md) | JSTECH como Tech Provider |

## 5. Ordem de construção

1. Base: repositório, banco, separação entre empresas e login.
2. Cadastros e agenda, com testes de concorrência.
3. Painel web.
4. WhatsApp: conexão, fluxo por botões e lembretes.
5. Fila de vagas.
6. Pilotos.
7. Primeira leva: IA, sinal, recorrência, avaliação e Google Agenda.

## 6. O que já existe

[`backend/`](../../backend/) tem a base (empresas, login e separação entre empresas, RF01 a RF03), os cadastros e a agenda (RF05 a RF12), a conversa por WhatsApp com lembretes e fila de vagas (testadas com um substituto da Meta), o painel web em [`web/`](../../web/), e duas regras da primeira leva: confirmação antes de gravar (RF33) e datas da recorrência (RF39). A confirmação guarda o estado em memória até passar para o PostgreSQL ([0007](decisoes/0007-estado-da-conversa.md)).

## 7. Em aberto

- Medir o acerto do modelo de IA e da transcrição em português.
- Aprovação da JSTECH como Tech Provider.
