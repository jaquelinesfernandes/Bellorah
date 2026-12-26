# 0002 — Assistente de IA

Data: 25/12/2026 · Status: aceita

## Contexto
A primeira leva inclui um assistente que entende texto livre e áudio (RF31 a RF37 do [PRD](../../prd.md)).

## Decisão
Seguir o desenho abaixo e usar o Claude Haiku 5.5. Antes de liberar, medir o acerto em conversas em português; o Sonnet 5.6 é a alternativa se não bastar.

## Desenho
- O modelo interpreta a mensagem e consulta a agenda por ferramentas limitadas à empresa e ao cliente da conversa.
- O modelo **não grava**. Ele cria uma proposta; o sistema executa quando o cliente toca no botão de confirmação (RF33).
- O fornecedor fica atrás de uma interface própria, para permitir troca.
- A transcrição de áudio é um serviço à parte: a API de mensagens da Claude não recebe áudio.

## Opções de modelo

Preços da API da Anthropic por milhão de tokens (entrada / saída), referência de 10/12/2026.

| Modelo | Preço | Observação |
|---|---|---|
| Claude Opus 5.6 | US$ 4 / 20 | Mais capaz dos três; custo acima do plano de entrada. Exige retenção de dados de 30 dias |
| Claude Sonnet 5.6 | US$ 2 / 10 | Intermediário; ainda caro para o plano de entrada |
| Claude Haiku 5.5 | US$ 0,10 / 0,50 | Cabe no preço; qualidade a comprovar nas conversas |

Outros fornecedores não foram comparados. A estimativa por empresa está no [plano de negócio](../../plano-de-negocio.md#custo-da-ia-por-empresa).

## Critério de escolha
Testar Haiku 5.5 e Sonnet 5.6 com o mesmo conjunto de conversas em português, medindo acerto do pedido, custo e tempo de resposta. Adotar Haiku 5.5 se o acerto for suficiente.

## Em aberto
- Medir o acerto do modelo.
- Definir o limite de uso por empresa.
- Revisar a política da Meta para assistentes de IA e o contrato de tratamento de dados.
