# Concorrentes e benchmarking — Bellorah

v0.4 · 26/12/2026

> O Bellorah atende somente salões de beleza. Os produtos voltados a barbearias seguem na comparação como referência de preço e de recursos.
>
> Dados das páginas de venda dos próprios fornecedores, lidas em 24/12/2026 (Bonitta em 25/12/2026). Não testamos os produtos. "Não informa" significa que a página não diz, e não que o recurso não existe. Preços mensais, sem desconto anual.

## 1. Comparativo

| Produto | Entrada | Teste | WhatsApp | API oficial | Outros destaques |
|---|---|---|---|---|---|
| [Bonitta](https://www.bonitta.app/) | Grátis (100 agend., 1 prof.); R$ 29,90; R$ 39,90 com lembrete | 14 dias | No plano de R$ 99,90: número próprio e IA | Sim, com coexistência | Lista de espera, sinal, comissões, caixa, fidelidade |
| [Genda](https://genda.work/) | Grátis (50 msg); R$ 39,90 (1 prof.) | 5 dias | Lembretes; número próprio por QR code | Não informa | Sinal Pix em planos pagos |
| [Barbeiro.app](https://www.barbeiro.app/) | R$ 29,90 sem lembrete; R$ 39,90 com; R$ 99,90 com IA e número próprio | 14 dias | No plano de R$ 99,90, a IA agenda e remarca | Sim | Sinal, comissões, financeiro |
| [Reservei](https://reservei.app.br/) | Grátis (30 agend.); R$ 34,99; R$ 79,90 com IA | 1 mês (promoção até 31/12/2026) | Lembretes; IA a partir de R$ 79,90 | Não informa | Lista de espera, clube de assinatura |
| [ZapCorte](https://www.zapcorte.com.br/) | R$ 69,90 (1 prof.) | 7 dias | Lembretes incluídos; agendamento por link | Não informa | Pix, CRM, estoque |
| [AppBarber](https://www.appbarber.com.br) | R$ 79,90 (1 prof.) | 30 dias | Lembretes, canal não informado | Não informa | App para o cliente, comissões |
| [Trinks](https://negocios.trinks.com/planos/) | R$ 76 ou R$ 110 (1–2 prof.; a página não deixa claro) | 5 dias | Lembretes e IA como adicionais, sem preço | Não informa | Marketplace, pagamentos, comissões |
| [Opero](https://operosistemas.com.br/) | R$ 59 (1 prof., 80 envios/mês) + tarifas da Meta | 7 dias | IA agenda na conversa; número próprio | Sim | Sinal, notas fiscais, assinatura. Sem fila de espera |
| [Wello](https://usewello.com.br/) | R$ 147 + R$ 30 por prof. adicional | 14 dias | IA agenda e remarca; mantém o número no celular | Sim | Financeiro, CRM. Não cita fila de espera |
| [BestBarbers](https://www.bestbarbers.app/sistema-para-barbearia) | a partir de R$ 299 | Não informa | IA como adicional | Não informa | App com a marca do cliente |
| [Avec](https://negocios.avec.app/avec-planos) | Sob consulta | Não informa | Agendamento, lembretes; IA adicional | Não informa | Pagamentos, comissões, estoque |
| [Booksy](https://biz.booksy.com/) | US$ 34,99 (página em inglês) | 14 dias | Não oferece; usa SMS e e-mail | — | Marketplace |

Não foi possível ler Simples Agenda (página sem conteúdo) nem Gendo (redirecionada para outro domínio).

## 2. Leitura

- **Lembrete por WhatsApp é commodity**, ofertado a partir de R$ 34,99.
- **Agendar dentro da conversa já existe** com API oficial: Barbeiro.app (R$ 99,90 com número próprio), Opero (R$ 59 mais tarifas, com limite de envios) e Wello (R$ 147). Eles usam IA.
- **Manter o número no celular** também já é oferecido (Wello; Opero quando o número é elegível).
- **Preencher horário cancelado não é exclusivo.** A Bonitta anuncia que a vaga cancelada vai para a lista de espera, e a Reservei tem lista de espera. Nenhuma das duas páginas lidas detalha o funcionamento. A Opero diz não ter fila, e a Wello não cita.
- **Nosso MVP não tem IA**, que entra na primeira leva, depois dos pilotos. Até lá, uma conversa por menus será comparada com assistentes de IA e precisa ser claramente rápida.

## 3. Onde o Bellorah se posiciona

| Critério | Lembrete por link (R$ 35–80) | IA na conversa (R$ 59–147) | Bellorah MVP (proposta) |
|---|---|---|---|
| Preço de entrada | Baixo | Médio a alto | R$ 39,90 (fundador R$ 29,90) + tarifas da Meta |
| Cliente agenda sem sair do WhatsApp | Em geral não | Sim | Sim, por botões e listas |
| Número próprio com API oficial | Não informado | Sim | Sim |
| Preenche horário cancelado | Raro ou não informado | Anunciado pela Bonitta | Sim, automaticamente |

## 4. Diferencial proposto

**"Cancelou? O Bellorah preenche o horário. No seu WhatsApp, a partir de R$ 39,90."**

1. **Recuperação de horário vago (principal).** Quem não achou horário entra numa fila. Quando há cancelamento, o sistema oferece a vaga na hora e confirma o primeiro que aceitar. O painel mostra quanto foi recuperado em reais, o que justifica a assinatura.
2. **Remarcar o de sempre em 2 toques.** O sistema propõe o mesmo serviço e profissional do último atendimento. É rápido sem depender de IA e gasta menos mensagens.
3. **Preço de entrada baixo**, com número próprio e API oficial.

### O que isso não garante

- O diferencial é copiável. A vantagem é chegar primeiro, num nicho e numa região.
- A oferta de vaga fora da janela de 24 horas exige modelo aprovado pela Meta, que pode classificá-lo como marketing (cerca de R$ 0,32 em vez de R$ 0,035).
- A demanda pelo recurso não foi validada.

## 5. Bonitta em detalhe

Referência para a revisão do plano. Operada pela Titan Software LTDA. A página lista o Barbeiro.app entre os produtos da "família". Fontes: [início](https://www.bonitta.app/), [funcionalidades](https://www.bonitta.app/funcionalidades), [WhatsApp com IA](https://www.bonitta.app/whatsapp-com-ia).

| Plano | 1 profissional | Profissional adicional | Destaques |
|---|---|---|---|
| Grátis | R$ 0 | Não tem | Até 100 agendamentos/mês e 5 serviços; confirmação por e-mail |
| Starter | R$ 29,90 | R$ 10 (até 3) | Sem WhatsApp para o cliente |
| Pro | R$ 39,90 (anual: R$ 31,92/mês) | R$ 20 | Confirmação e lembrete por WhatsApp, fidelidade, estoque, relatórios |
| WhatsApp Pro | R$ 99,90 (anual: R$ 79,92/mês) | R$ 20 | Número próprio, IA, marketing, NFS-e, loja |

- **Todos os planos pagos:** página de agendamento, caixa e comandas, comissões, despesas, assinaturas e pacotes, várias unidades.
- **Adicionais:** NFS-e (R$ 29,90), assistente de IA (R$ 29,90) e loja online (R$ 19,90). Há um plano Enterprise, com os adicionais incluídos e preço não visto.
- **Oferta:** 14 dias sem cartão. Primeiro mês a R$ 9,90 no Pro e R$ 19,90 no WhatsApp Pro para quem assina durante o teste.
- **Cliente final:** agenda por link, sem conta. Pela conversa, só com a IA.

## 6. Próximos passos

1. Testar como cliente Barbeiro.app, Opero, Wello e Reservei, contando toques, mensagens e tempo para agendar.
2. Perguntar a 10 donos: quantos cancelamentos há por semana, se a vaga é preenchida e quanto pagariam.
3. Revisar este comparativo a cada trimestre.
