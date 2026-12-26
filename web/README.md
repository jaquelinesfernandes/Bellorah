# Painel web

Next.js. Pensado primeiro para o celular. A API é chamada em `/api`, na mesma origem.

| Tela | Requisitos |
|---|---|
| Entrar e cadastrar | RF01, RF02 |
| Agenda (dia e semana) | RF10 a RF12 |
| Serviços e equipe | RF05 a RF07 |
| Fila | RF29 |
| WhatsApp | RF13 (vínculo manual) |

## Rodar

Suba o banco e a API como em [backend/README.md](../backend/README.md). Depois:

```sh
npm ci
npm run dev
```

Abra `http://localhost:3000`. Se a API não estiver em `http://127.0.0.1:8000`, defina `API_URL`.

## Verificar

```sh
npm run typecheck
npm run lint
npm run e2e
```

O `e2e` precisa do banco no Docker e do `uv sync` feito no backend. Usa o Edge instalado; para outro navegador, defina `E2E_BROWSER` (por exemplo, `chrome`). Ele grava no banco `bellorah_test`.
