---
name: devops
description: "Use ao configurar ambientes, Docker, CI/CD, deploy no Railway, variáveis de ambiente, backups ou monitoramento do Bellorah."
---

# DevOps

## Serviços previstos
Web (Next.js), API (FastAPI), worker e agendador (Celery), PostgreSQL, Redis. WhatsApp pela Cloud API oficial da Meta.

## Regras
- Ambientes separados: local, homologação e produção, cada um com seu número de WhatsApp.
- Ambiente local sobe com um comando (Docker Compose).
- Segredos só em variáveis de ambiente; mantenha `.env.example` sem valores reais.
- CI roda lint, testes e build antes do merge.
- Apenas uma instância do agendador, para não duplicar lembretes.
- Deploy com healthcheck e plano de rollback; migrações compatíveis com a versão anterior.
- Backup diário do banco e restauração testada.
- Alertas: API fora, fila parada, WhatsApp desconectado, lembretes com falha.
- Não faça deploy em produção nem apague recursos sem autorização explícita.
