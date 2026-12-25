---
name: seguranca
description: "Use ao implementar ou revisar autenticação, autorização, webhooks, dados pessoais, segredos, dependências ou isolamento entre empresas no Bellorah."
---

# Segurança

## Verificações obrigatórias
- Autorização no servidor em toda rota: o usuário pertence à empresa do recurso.
- Teste de acesso cruzado entre empresas para cada recurso novo.
- Webhooks autenticados, idempotentes e com limite de taxa.
- Senhas com Argon2 ou bcrypt; sessões com expiração; proteção contra força bruta.
- Entradas validadas; consultas parametrizadas; CORS restrito.
- Segredos nunca no código, em logs ou no histórico do Git.
- Dependências verificadas por vulnerabilidades.

## LGPD
- Coleta mínima: nome e telefone do cliente final. Sem dados de saúde no MVP.
- Opção de parar mensagens e de excluir dados.
- Telefones mascarados nos logs.
- Não use dados reais de clientes em testes.
