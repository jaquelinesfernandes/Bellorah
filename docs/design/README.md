# Identidade visual

v0.3 · 26/12/2026 · Status: **paleta B (ameixa) escolhida**

O painel usa a opção B. Todas as cores ficam no bloco `:root` de [globals.css](../../web/src/app/globals.css); trocar de opção é trocar esses valores.

## Opções de paleta

A tabela não inclui a cor das linhas divisórias: na opção B é `#e4dee6`.

| Opção | Fundo | Superfície | Texto | Texto suave | Borda | Principal |
|---|---|---|---|---|---|---|
| A — Verde-petróleo | `#f5f7f7` | `#ffffff` | `#16211f` | `#52605d` | `#7d8d89` | `#0b6b5d` |
| B — Ameixa (em uso) | `#f8f6f9` | `#ffffff` | `#211a25` | `#5f5566` | `#8d8194` | `#6b2d75` |
| C — Grafite e azul | `#f5f6f8` | `#ffffff` | `#171b22` | `#515a68` | `#7f8895` | `#1f4fa8` |

- **A — Verde-petróleo:** neutra.
- **B — Ameixa:** mais próxima do universo de salão, o único público do produto. **Escolhida.**
- **C — Grafite e azul:** sóbria; parece mais com sistema genérico.

## Contraste (WCAG 2.1 AA: texto 4,5; bordas de controle 3)

| Opção | Texto no fundo | Texto suave no fundo | Branco no principal | Principal no fundo | Borda na superfície |
|---|---|---|---|---|---|
| A — Verde-petróleo | 15.4 | 6.1 | 6.4 | 6.0 | 3.5 |
| B — Ameixa (em uso) | 15.8 | 6.6 | 9.3 | 8.7 | 3.7 |
| C — Grafite e azul | 16.0 | 6.4 | 7.7 | 7.1 | 3.6 |

## Já definido no painel

- **Fonte:** a do sistema do aparelho, sem download.
- **Espaços:** 4, 8, 12, 16 e 24 px. **Raio:** 8 px.
- **Toque:** controles com pelo menos 44 px.
- **Status do horário:** símbolo e texto, nunca só cor (● Marcado, ✓ Realizado, ✕ Falta, — Cancelado).

Falta definir a marca (logotipo e nome no visual), que depende da verificação no INPI.
