# 0012 — Pix do sinal

Data: 25/12/2026 · Status: aceita

## Contexto
O sinal reduz faltas (RF38).

## Opções
1. Mercado Pago.
2. Efí.
3. Asaas.

## Decisão
Mercado Pago, com cada salão conectando a própria conta. A Bellorah não recebe nem guarda o dinheiro.

## Como foi implementada (28/12/2026)
O salão cola o token da própria conta, guardado cifrado. O pagamento é confirmado por consulta a cada minuto, sem webhook. Testado só com um substituto do Mercado Pago.

## Consequências
- A taxa é paga pelo salão; confirmar o valor oficial (cerca de 0,99% em fontes de terceiros).
- O salão precisa ter conta no Mercado Pago.
