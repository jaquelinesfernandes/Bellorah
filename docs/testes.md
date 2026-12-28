# Testes

v0.1 · 28/12/2026

## Automáticos

Na raiz, com o Docker ligado:

```powershell
./testar.ps1
```

Roda lint, tipos, os testes do backend e os de ponta a ponta no navegador. O CI roda os mesmos verificadores em cada pull request.

Os testes usam o banco `bellorah_test` e substitutos da Meta, da Anthropic, da Groq e do Mercado Pago. Nenhuma mensagem, cobrança ou chamada de IA é real.

## Demonstração com dados fictícios

Em `backend/`, com o banco migrado:

```powershell
$env:DEMO_EMAIL="demo3@studio.example.com"; $env:DEMO_PASSWORD="escolha-uma-senha"
uv run --env-file .env python -m bellorah.demo
```

Cria equipe, serviços, um mês de agenda, fila de espera, cancelamentos, uma folga, sinais pagos e vencidos, o link de agendamento e um login de profissional (o e-mail do dono com `ana.` na frente, mesma senha). Não vincule um WhatsApp real a esse salão: os telefones são inventados.

## Roteiro manual

| Funcionalidade | O que fazer | Esperado |
|---|---|---|
| Agenda | Abrir o dia, marcar, remarcar e cancelar | O horário muda de estado e libera a vaga |
| Sinal na agenda | Abrir os próximos horários | Alguns mostram "Sinal pago" ou "Sinal não pago" |
| Resumo | Aba Resumo | Faturamento, faltas, ocupação, fila e cancelamentos |
| Fila | Aba Fila | Dois pedidos aguardando |
| Folga | Equipe, primeira pessoa | Uma semana bloqueada daqui a 15 dias |
| Link | Abrir o link impresso pela demonstração, em janela anônima | Marca sem login |
| Dados do salão | Trocar o nome e salvar | O cabeçalho acompanha |
| Presença | Responder "Confirmar" ao lembrete (só com a Meta) | A agenda mostra "Presença confirmada" |
| Excluir cliente | Dados do salão, informar o telefone | Nome vira "Cliente removida" e os horários futuros são cancelados |
| Profissional | Entrar com `ana.` + e-mail do dono | Só a agenda dela, sem telefone nem "Novo horário" |
| Convite | Equipe, outra pessoa, "Enviar convite" e abrir http://127.0.0.1:58025 | Link para criar a senha |
| Senha | "Esqueci minha senha" e abrir http://127.0.0.1:58025 | Link chega e a senha muda |

Precisam de contas externas: conversa no WhatsApp e IA ([Meta](configurar-meta.md), [chaves](configurar-ia-e-pix.md)) e Pix real. Sem elas, esses fluxos são cobertos só pelos testes automáticos.
