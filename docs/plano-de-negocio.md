# Plano de negócio — Bellorah

v0.5 · 26/12/2026

> Os itens marcados como **hipótese** ou **proposta** ainda não foram validados com clientes. Concorrentes e fontes estão em [benchmarking](benchmarking.md) e [Fontes](#fontes).

## 1. Resumo

Bellorah é um SaaS que liga o WhatsApp de salões de beleza à agenda do salão, pela API oficial da Meta. O cliente final agenda, cancela e remarca pela conversa e recebe lembretes. Depois dos pilotos, um assistente de IA passa a entender texto livre e áudio. O dono gerencia tudo em um painel web. A assinatura começa em R$ 39,90 por mês.

## 2. Problema

*(Hipóteses a validar em entrevistas.)*

- O profissional precisa parar o atendimento para responder mensagens.
- Pedidos fora do horário comercial viram cliente perdido.
- A agenda em papel ou de memória gera conflitos.
- Faltas e cancelamentos de última hora deixam a cadeira vazia.

## 3. Proposta de valor

**"Cancelou? O Bellorah preenche o horário."**

- O cliente agenda no WhatsApp do próprio negócio, sem instalar nada.
- Vaga cancelada é oferecida automaticamente a quem está na fila.
- Repetir o último serviço leva 2 toques.
- Lembretes automáticos reduzem faltas.
- O cliente pede o horário escrevendo ou falando, do jeito dele (primeira leva).

Detalhes em [diferencial proposto](benchmarking.md#4-diferencial-proposto).

### Primeira leva, depois dos pilotos *(proposta)*

| Recurso | O que faz | Depende de |
|---|---|---|
| Assistente de IA | Entende texto livre e áudio para agendar, remarcar, cancelar e responder dúvidas do negócio | Modelo de linguagem e transcrição de áudio |
| Sinal por Pix | Cobra uma parte do valor para reservar o horário | Provedor de pagamento |
| Agendamento recorrente | Repete o horário na frequência escolhida | Agenda do MVP |
| Pedido de avaliação | Pede a opinião do cliente depois do atendimento | Modelo de mensagem aprovado pela Meta |
| Google Agenda | Mostra os horários na agenda do profissional | Integração com o Google |

Regras do assistente:

- Só grava, altera ou cancela depois de o cliente confirmar o resumo.
- Usa a agenda real para informar horários livres.
- Trata apenas de assuntos do negócio.
- Passa para uma pessoa quando não entende.
- Os botões continuam disponíveis.

## 4. Público-alvo

| Segmento | Perfil inicial | Particularidade |
|---|---|---|
| Salões de beleza | 1 a 10 profissionais | Serviços longos e combinados |

O Bellorah atende somente salões de beleza (decidido em 26/12/2026). Barbearias estão fora do público-alvo.

**Quem compra:** o dono, que muitas vezes também atende. O cliente de entrada é o profissional sozinho ou a equipe pequena.

## 5. Mercado

- Cerca de 236 mil empresas de beleza foram formalizadas no Brasil em 2025, alta de 18,5% sobre 2024, 94% delas MEI (Sebrae).
- Há cerca de 942 mil estabelecimentos ativos de cabeleireiro, manicure e pedicure, segundo análise de dados da Receita Federal publicada pela Sensomarket. O recorte inclui estabelecimentos que não são salões, como barbearias, então o alcance real é menor.

Ilustração de alcance (**hipótese**): 0,1% de 942 mil são cerca de 940 assinantes. Com receita média de R$ 60, isso é cerca de R$ 56 mil por mês.

## 6. Concorrência

O mercado é disputado: lembretes por WhatsApp partem de R$ 34,99, e o agendamento por conversa com API oficial já é vendido entre R$ 59 e R$ 147. A [Bonitta](benchmarking.md#5-bonitta-em-detalhe) oferece assistente de IA com texto e áudio e anuncia lista de espera. Por isso, IA e fila de vagas não são diferenciais exclusivos. Ver [benchmarking](benchmarking.md).

## 7. Planos e preços (proposta)

| Plano | Preço/mês | Preço fundador | Profissionais |
|---|---|---|---|
| Solo | R$ 39,90 | **R$ 29,90** | 1 |
| Equipe | R$ 69,90 | R$ 49,90 | até 4 |
| Salão | R$ 119,90 | R$ 89,90 | até 10 |

- **Preço fundador:** para os 20 primeiros clientes, garantido por 12 meses, em troca de feedback.
- **Teste:** 30 dias sem cartão na assinatura Bellorah.
- **Mesmos recursos em todos os planos.** Muda o número de profissionais.
- **Tarifas da Meta** não estão incluídas: o negócio paga direto à Meta.
- **Assistente de IA:** preço a definir. Tem custo por uso para a Bellorah, então pode exigir adicional, plano próprio ou limite de conversas. Como referência, a Bonitta cobra R$ 29,90 pelo adicional.

### Custo da Meta para o negócio

Estimativa com 5 mensagens de serviço e 1 lembrete por agendamento, a R$ 0,035 por mensagem cobrada. As primeiras 1.000 mensagens de serviço do mês são grátis por número.

| Agendamentos/mês | Tarifa estimada |
|---|---|
| 120 | cerca de R$ 4 |
| 300 | cerca de R$ 28 |
| 500 | cerca de R$ 70 |

A tarifa em reais vem de fontes secundárias, e a de mensagem de serviço acima da franquia foi assumida igual à de utilidade. Com 10 mensagens por agendamento, 300 agendamentos custariam cerca de R$ 80. **Confirmar na tabela oficial da Meta.**

### Por que o negócio paga a Meta

É o que permite o preço baixo sem que a Bellorah assuma um custo variável. A desvantagem é exigir cartão cadastrado na Meta, o que atrapalha a adesão: a implantação precisa ser assistida. Incluir a tarifa no preço provavelmente exige parceria com linha de crédito junto à Meta (Solution Partner) ou um intermediário. **A confirmar.**

## 8. Aquisição dos primeiros clientes

*(Hipóteses.)*

1. **Fundadores:** 20 negócios na mesma região, com implantação presencial ou por vídeo.
2. **Oferta:** 30 dias de teste e preço fundador.
3. **Prova:** mostrar no painel o valor recuperado com vagas preenchidas.
4. **Indicação:** um mês grátis por indicação convertida.
5. **Anúncios:** só depois de validar a retenção.

## 9. Finanças

**Todos os valores são hipóteses** e não incluem a primeira leva: o custo da IA, da transcrição de áudio e do Pix ainda precisa ser estimado. Com as tarifas da Meta pagas pelo negócio, da assinatura saem cerca de 4% de meio de pagamento e 6% de impostos.

| Custo fixo mensal | Receita média R$ 40 (fundadores) | Receita média R$ 60 (tabela) |
|---|---|---|
| Margem de contribuição por empresa | cerca de R$ 36 | cerca de R$ 54 |
| R$ 500 (infraestrutura e ferramentas) | 14 empresas | 10 empresas |
| R$ 10.500 (com R$ 10 mil de pró-labore) | 292 empresas | 195 empresas |

O preço baixo facilita a entrada, mas exige perto de 200 assinantes na tabela cheia para pagar um pró-labore de R$ 10 mil. Implantação e suporte assistidos consomem tempo e não estão no cálculo.

### Custo da IA por empresa

Estimativa para 300 agendamentos por mês. **Hipóteses:** 5 chamadas ao modelo por agendamento, cada uma com 3.000 tokens de entrada e 300 de saída, sem cache, a R$ 5,50 por dólar. Não inclui a transcrição de áudio. Preços de referência em [decisão 0002](arquitetura/decisoes/0002-assistente-de-ia.md).

| Modelo | US$/mês | Cerca de R$/mês |
|---|---|---|
| Claude Opus 5.6 | 27,00 | 149 |
| Claude Sonnet 5.6 | 13,50 | 74 |
| Claude Haiku 5.5 | 0,68 | 4 |

Com os dois maiores, o custo passa do preço do plano de R$ 39,90. A escolha do modelo define se a IA cabe no plano. Medir com conversas reais antes de fixar o preço.

## 10. Riscos

| Risco | Impacto | Mitigação |
|---|---|---|
| Adesão travada no cadastro na Meta (conta empresarial, verificação, cartão) | Crítico para MEI | Testar com um piloto antes de construir o fluxo; implantação assistida |
| JSTECH precisa ser aprovada como Tech Provider para conectar clientes | Atrasa o lançamento | Iniciar o processo já; avaliar um intermediário homologado |
| Coexistência com o app do WhatsApp indisponível para o número | Dono não quer migrar | Testar no Brasil; informar antes da venda |
| Coexistência desativa listas de transmissão e não sincroniza grupos | Dono que usa listas resiste | Avisar na implantação e validar nas entrevistas |
| Aumento de tarifa ou de regras da Meta | Custo maior para o cliente | Conversa curta; acompanhar as mudanças |
| Concorrentes com IA e preço parecido | Comparação desfavorável | Foco em vaga recuperada e rapidez |
| Custo da IA e do áudio acima do previsto | Margem negativa | Medir o custo por conversa antes de fixar o preço; limite de uso |
| IA entende errado o pedido | Horário errado e perda de confiança | Confirmação do resumo antes de gravar; passagem para uma pessoa |
| Texto e áudio enviados a um fornecedor de IA | Exposição de dados pessoais | Informar o cliente, contrato com o fornecedor, não guardar o áudio além do necessário |
| Regras da Meta para assistentes de IA no WhatsApp | Bloqueio do recurso | Limitar o assistente ao negócio e confirmar a política vigente |
| Margem baixa por cliente | Suporte caro inviabiliza | Autoatendimento progressivo; medir tempo de suporte |
| Vazamento de dados ou descumprimento da LGPD | Multa e perda de confiança | Isolamento por empresa, coleta mínima, contrato de tratamento |

## 11. Roteiro

| Fase | Entrega | Critério para avançar (hipótese) |
|---|---|---|
| 0. Validação | 10 entrevistas, teste dos concorrentes e da Cloud API | 5 interessados em pilotar |
| 1. MVP | Cadastros, agenda, WhatsApp, lembretes, fila de vagas, multiempresa | 5 pilotos usando toda semana |
| 2. Comercialização e primeira leva | Cobrança, autoatendimento, assistente de IA, sinal por Pix, recorrência, avaliação e Google Agenda | 20 assinantes pagantes |
| 3. Expansão | CRM e dashboard | Cancelamento mensal abaixo de 5% |
| 4. Inteligência | Previsão de faltas | Histórico suficiente |

## 12. Pendências

- Entrevistar donos de salões.
- Confirmar tarifas, coexistência e programa de parceiros na documentação da Meta.
- Definir capital, equipe, pró-labore e prazo.
- Estimar o custo de IA e transcrição por agendamento e definir o preço do assistente.
- Escolher o fornecedor de IA, o de transcrição e o de pagamento por Pix.
- Verificar a marca "Bellorah" (INPI e domínio).
- Definir pessoa jurídica, termos de uso e política de privacidade.

## Fontes

Consultadas em 24/12/2026. Fontes de concorrentes estão no [benchmarking](benchmarking.md).

- [Meta: preços da plataforma WhatsApp Business](https://developers.facebook.com/docs/whatsapp/pricing) (franquia de 1.000 mensagens de serviço)
- [Meta: coexistência com o app WhatsApp Business](https://developers.facebook.com/documentation/business-messaging/whatsapp/embedded-signup/onboarding-business-app-users)
- [Opero: tarifas em reais](https://operosistemas.com.br/) (fonte secundária para R$ 0,035)
- [Agência Sebrae: negócios de beleza abertos em 2025](https://agenciasebrae.com.br/cultura-empreendedora/a-cada-hora-27-negocios-de-beleza-sao-abertos-no-pais-crescimento-foi-de-185-em-2025/)
- [Sensomarket: mercado de salões de beleza](https://sensomarket.com.br/blog/mercado-de-saloes-de-beleza-no-brasil/)
