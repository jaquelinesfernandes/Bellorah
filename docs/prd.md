# PRD — Bellorah

v0.5 · 28/12/2026

Contexto de negócio: [plano de negócio](plano-de-negocio.md). A arquitetura será tratada [à parte](arquitetura/README.md).

> Itens marcados com **(proposta)** são sugestões ainda não aprovadas.

## 1. Objetivo

Permitir que o cliente de um salão de beleza agende, cancele e remarque pelo WhatsApp, sem intervenção da equipe, com a agenda sempre correta.

## 2. Usuários

| Persona | Necessidade | Canal |
|---|---|---|
| Dono | Configurar o negócio e acompanhar a agenda | Painel web |
| Profissional | Ver os próprios horários | Painel web (proposta) |
| Cliente final | Marcar e mudar horários rapidamente | WhatsApp |
| Administrador da plataforma | Gerir empresas e dar suporte | Interno |

## 3. Escopo

**No MVP:** cadastro de empresas, serviços e profissionais; agenda com cálculo de horários livres; fluxo pela API oficial do WhatsApp (Meta); fila para vagas canceladas; lembretes automáticos; várias empresas com dados separados.

Em 28/12/2026, o link de agendamento, o resumo do mês, o assistente de IA e o sinal por Pix foram antecipados.

**Primeira leva, depois dos pilotos** ([requisitos](#48-primeira-leva)): assistente de IA para texto e áudio, sinal por Pix, agendamento recorrente, pedido de avaliação e Google Agenda.

**Mais adiante:** CRM, dashboard, previsão de faltas.

**Fora do produto:** barbearias e outros tipos de negócio. O Bellorah atende somente salões de beleza.

**Fora do MVP (proposta):** pagamento ou sinal do cliente final, comissões, estoque, nota fiscal, aplicativo móvel, várias unidades por empresa, campanhas de marketing, aulas e turmas.

## 4. Requisitos funcionais

Prioridade: **P0** indispensável para o piloto, **P1** necessário para vender.

### 4.1 Empresas e acesso

| ID | Requisito | Prioridade |
|---|---|---|
| RF01 | Cadastrar empresa com nome, telefone, endereço e fuso horário | P0 |
| RF02 | Login do dono e recuperação de senha | P0 |
| RF03 | Cada empresa acessa somente os próprios dados | P0 |
| RF04 | Perfis de dono e profissional, com convite por e-mail ([decisão 0015](arquitetura/decisoes/0015-acesso-do-profissional.md)) | P1 |

### 4.2 Serviços e profissionais

| ID | Requisito | Prioridade |
|---|---|---|
| RF05 | Cadastrar serviço com nome, duração e preço | P0 |
| RF06 | Cadastrar profissional e os serviços que executa | P0 |
| RF07 | Definir jornada semanal, intervalos, folgas e bloqueios | P0 |

### 4.3 Agenda

| ID | Requisito | Prioridade |
|---|---|---|
| RF08 | Calcular horários livres pela duração, jornada, bloqueios e agendamentos | P0 |
| RF09 | Impedir sobreposição de horários do mesmo profissional, mesmo em pedidos simultâneos | P0 |
| RF10 | Criar, editar, cancelar e remarcar pelo painel | P0 |
| RF11 | Visão por dia e semana, filtrada por profissional | P0 |
| RF12 | Marcar atendimento como realizado ou falta | P1 |

A marcação de faltas entra já no MVP para formar o histórico da futura previsão.

### 4.4 WhatsApp

Canal: **WhatsApp Cloud API oficial da Meta** ([decisão 0001](arquitetura/decisoes/0001-whatsapp-api-oficial.md)). Sem IA no MVP: a conversa usa botões e listas. Mensagens iniciadas pelo negócio fora da janela de 24 horas usam modelos aprovados pela Meta.

| ID | Requisito | Prioridade |
|---|---|---|
| RF13 | Conectar o número da empresa pelo cadastro incorporado da Meta e exibir o estado da conexão e do pagamento | P0 |
| RF14 | Identificar o cliente pelo telefone e pedir o nome no primeiro contato | P0 |
| RF15 | Agendar: serviço, profissional (ou "qualquer um"), data, horário, confirmação | P0 |
| RF16 | Consultar, cancelar e remarcar os próprios horários | P0 |
| RF17 | Transferir para atendimento humano e pausar o automático | P0 |
| RF18 | Tratar resposta inválida e conversa abandonada | P0 |
| RF19 | Permitir ao cliente parar de receber mensagens | P0 |

### 4.5 Lembretes e avisos

| ID | Requisito | Prioridade |
|---|---|---|
| RF20 | Confirmar o agendamento por mensagem | P0 |
| RF21 | Enviar lembrete 24 h antes, com opções de confirmar, remarcar ou cancelar (proposta) | P0 |
| RF22 | Configurar a antecedência do lembrete | P1 |
| RF23 | Avisar o cliente quando o negócio altera ou cancela | P0 |
| RF24 | Não enviar lembrete de horário cancelado nem duplicado | P0 |

### 4.6 Diferenciais (propostas)

| ID | Requisito | Prioridade |
|---|---|---|
| RF26 | Oferecer repetir o último serviço e profissional em 2 toques | P0 |
| RF27 | Permitir ao cliente entrar na fila de um dia ou período sem horário | P0 |
| RF28 | No cancelamento, oferecer a vaga à fila e confirmar só o primeiro que aceitar | P0 |
| RF29 | Mostrar no painel as vagas preenchidas pela fila e o valor recuperado | P1 |
| RF30 | Pausar o automático quando a equipe responder pelo app do WhatsApp (depende da coexistência) | P0 |
| RF42 | Cliente agendar pelo link público do salão, sem login | P1 |
| RF43 | Resumo do mês no painel: faturamento, faltas, ocupação e vagas recuperadas | P1 |
| RF44 | Registrar a presença confirmada pelo lembrete e mostrá-la na agenda | P1 |
| RF45 | Excluir os dados de uma cliente, a pedido (LGPD) | P0 |

### 4.7 Assinatura

| ID | Requisito | Prioridade |
|---|---|---|
| RF25 | Plano, período de teste, cobrança e limites (proposta: manual nos pilotos) | P1 |

### 4.8 Primeira leva

Depois dos pilotos. Os detalhes marcados como proposta precisam de aprovação.

| ID | Requisito | Prioridade |
|---|---|---|
| RF31 | O assistente entende texto livre para agendar, remarcar, cancelar e consultar horários | P0 |
| RF32 | O assistente entende mensagens de áudio | P0 |
| RF33 | Nenhum horário é criado, alterado ou cancelado sem o cliente confirmar o resumo por botão; o assistente apenas propõe | P0 |
| RF34 | O assistente informa somente horários, preços e dados cadastrados pelo negócio, e não trata de outros assuntos | P0 |
| RF35 | Quando não entende ou o cliente pede, a conversa passa para uma pessoa | P0 |
| RF36 | Se a IA ou a transcrição falhar, o fluxo por botões continua funcionando | P0 |
| RF37 | O negócio liga ou desliga o assistente, e o cliente é informado de que fala com um assistente automático | P0 |
| RF38 | Cobrar sinal por Pix e liberar o horário se não for pago no prazo | P1 |
| RF39 | Criar agendamento que se repete a cada N semanas, dentro do limite de 60 dias | P1 |
| RF40 | Pedir avaliação depois do atendimento realizado | P1 |
| RF41 | Enviar os horários do profissional para o Google Agenda | P1 |

Regras: a confirmação pendente vale por 15 minutos (aprovada); uma nova proposta substitui a anterior; a recorrência mantém o mesmo horário local.

Critérios de aceite:

- Um botão de confirmação antigo, vencido ou repetido não altera a agenda.
- Uma mensagem que tente dar ordens ao assistente não grava nada nem expõe dados de outro cliente ou empresa.
- Com a IA fora do ar, o cliente ainda conclui o agendamento pelos botões.

## 5. Regras de negócio (propostas)

1. Antecedência mínima para agendar: 1 hora, configurável.
2. Antecedência mínima para cancelar ou remarcar: 2 horas, configurável.
3. Agendamento até 60 dias à frente.
4. Horários são armazenados em UTC e exibidos no fuso da empresa.
5. Remarcação só libera o horário antigo depois de garantir o novo.
6. Horários livres são oferecidos de 15 em 15 minutos.
7. Também no painel, não se agenda fora da jornada, sobre bloqueio ou sobre outro horário.
8. Não se cria bloqueio sobre agendamento em aberto: é preciso remarcar ou cancelar antes.
9. Quem marca com menos de 24 h de antecedência não recebe lembrete.
10. O automático volta 30 minutos depois de a equipe assumir a conversa, ou quando o cliente envia MENU. Uma conversa parada há 30 minutos recomeça.
11. PARAR interrompe lembretes e avisos; VOLTAR reativa.
12. Vaga liberada é oferecida a 3 pessoas por vez, as mais antigas na fila; fica com quem aceitar primeiro. Sem aceite em 30 minutos, ou com todas recusando, passa às 3 seguintes.
13. Não se oferece vaga que começa em menos de 1 hora, nem a quem a liberou.
14. Cada cliente pode estar em até 3 filas. PARAR tira de todas.

15. Pelo link público: até 3 horários em aberto por telefone e 30 agendamentos por hora em cada salão. Não dá para consultar, mudar ou cancelar pelo link.
16. O sinal é um percentual do serviço, desligado por padrão. Sem pagamento em 35 minutos, o horário é cancelado. A devolução é feita pelo salão no Mercado Pago. Vaga aceita pela fila e horário criado no painel não cobram sinal.
17. O assistente faz até 300 pedidos por dia por salão e 30 por cliente; acima disso, a conversa segue pelos botões.
18. O link de recuperação de senha vale 1 hora, uma única vez, com até 3 pedidos por hora.
19. A confirmação de presença vale para o horário: remarcar a apaga.
20. Ao excluir uma cliente, os horários futuros são cancelados sem aviso e os passados ficam sem identificação.
21. Por endereço IP e por hora: 30 tentativas de login, 5 cadastros, 10 pedidos de senha e 10 agendamentos pelo link. Só atrás de um proxy (`CLIENT_IP_BEHIND_PROXY=true`).
22. O profissional vê só a própria agenda, sem o telefone das clientes, e marca "Realizado" ou "Faltou". Desativá-lo na equipe corta o acesso.

As regras 1 a 3 valem para o cliente no WhatsApp e no link público (a 2 só no WhatsApp); o painel não as aplica.

## 6. Fluxo principal

1. O cliente envia uma mensagem.
2. O sistema apresenta: agendar, meus horários, falar com atendente.
3. O cliente escolhe serviço, profissional, dia e horário.
4. O sistema revalida a disponibilidade, grava e confirma.
5. O lembrete é enviado antes do horário.

Se o horário for ocupado durante a conversa, o sistema avisa e oferece alternativas.

## 7. Critérios de aceite

- Dois clientes confirmando o mesmo horário ao mesmo tempo resultam em um único agendamento.
- Um usuário de uma empresa não consegue ler nem alterar dados de outra, nem trocando identificadores na requisição.
- A mesma mensagem recebida duas vezes não cria dois agendamentos.
- Um cliente conclui o agendamento pelo WhatsApp sem ajuda humana.
- Um dono cadastra o negócio e fica pronto para receber agendamentos em até 30 minutos.

## 8. Requisitos não funcionais (propostas)

| Área | Meta |
|---|---|
| Custo de mensagens | Até 5 mensagens de serviço enviadas por agendamento concluído |
| Desempenho | Resposta no WhatsApp em até 5 s em 95% dos casos; painel em até 2 s |
| Disponibilidade | 99,5% ao mês |
| Custo de IA | Medido por conversa, com limite de uso por empresa (primeira leva) |
| Segurança | HTTPS, senhas com hash, segredos fora do repositório, validação de webhooks |
| LGPD | Coleta mínima (nome e telefone), exclusão a pedido, sem dados de saúde no MVP |
| Recuperação | Backup diário e restauração testada |
| Observabilidade | Logs sem dados pessoais, alerta de WhatsApp desconectado e de lembrete com falha |
| Interface | Português do Brasil, painel utilizável no celular, WCAG 2.1 AA |

Na primeira leva, texto e áudio passam por fornecedores de IA e de transcrição: informar o cliente e não guardar o áudio depois de transcrito.

Na LGPD, o salão é o controlador dos dados dos clientes e a Bellorah é a operadora. Validar com apoio jurídico.

## 9. Métricas de sucesso (metas hipotéticas)

| Métrica | Meta no piloto |
|---|---|
| Agendamentos feitos pelo WhatsApp sem intervenção | 60% |
| Conversas de agendamento concluídas | 70% |
| Faltas, comparadas à situação anterior | redução de 20% |
| Vagas canceladas preenchidas pela fila | 30% |
| Empresas piloto ativas após 60 dias | 80% |
| Conflitos de agenda | zero |

É preciso registrar a taxa de faltas de cada piloto antes de ligar o sistema.

## 10. Perguntas em aberto

1. A coexistência (app e Cloud API no mesmo número) funciona para os números dos pilotos? Sem ela, o RF30 muda e o atendimento humano passa a ser pelo painel.
2. A Meta classifica a oferta de vaga (RF28) como utilidade ou marketing?
3. Respondida: a JSTECH será Tech Provider ([decisão 0013](arquitetura/decisoes/0013-tech-provider.md)).
4. Respondida: sim, só de consulta e resultado do atendimento ([0015](arquitetura/decisoes/0015-acesso-do-profissional.md)).
5. O cliente pode agendar vários serviços em sequência? (comum em salões)
6. Qual o valor e o prazo do sinal, e o que acontece com ele no cancelamento?
7. Respondida: Claude Haiku 5.5 e Whisper na Groq ([0002](arquitetura/decisoes/0002-assistente-de-ia.md), [0011](arquitetura/decisoes/0011-transcricao-de-audio.md)); falta medir o acerto.
8. O assistente de IA é incluído no plano ou cobrado à parte?
