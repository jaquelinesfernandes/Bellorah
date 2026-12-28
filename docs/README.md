# Documentação do Bellorah

Bellorah é um SaaS para salões de beleza que liga o WhatsApp do salão à agenda, pela API oficial da Meta.

| Documento | Conteúdo | Status |
|---|---|---|
| [Plano de negócio](plano-de-negocio.md) | Problema, mercado, concorrência, preços, finanças, riscos | Rascunho v0.5 |
| [Benchmarking](benchmarking.md) | Concorrentes, comparativo e diferencial proposto | v0.4 |
| [PRD](prd.md) | Escopo do MVP e da primeira leva, requisitos, critérios de aceite, métricas | Rascunho v0.5 |
| [Arquitetura](arquitetura/README.md) | Visão geral e decisões 0001 a 0014 | Aprovada v0.2 |
| [Publicação](publicacao.md) | Serviços, variáveis e passos no Railway | Preparada, não publicada |
| [Configurar a Meta](configurar-meta.md) | Passo a passo do WhatsApp no ambiente local | Preparado, não configurado |
| [Chaves da IA e do Pix](configurar-ia-e-pix.md) | O que preencher para testar IA, áudio e sinal | Preparado, sem chaves |
| [Testes](testes.md) | Comando único, demonstração e roteiro manual | v0.1 |
| [Design](design/README.md) | Opções de paleta e regras visuais | v0.3, paleta B (ameixa) |

## Convenções

- Documentos em português, em Markdown.
- Toda afirmação é **fato com fonte** ou **hipótese** marcada como tal.
- Mudança de escopo atualiza o PRD no mesmo commit ou pull request que o código.
- Decisões técnicas viram registros em `arquitetura/decisoes/` (um arquivo por decisão).

As skills de apoio ao desenvolvimento ficam em [`.claude/skills/`](../.claude/skills/).
