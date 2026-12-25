# Backend

Regras de domínio da primeira leva, em Python puro. Ainda não há API, banco, WhatsApp nem IA ligados.

| Módulo | Requisito |
|---|---|
| `bellorah.confirmation` | RF33: nada muda na agenda sem confirmação do cliente |
| `bellorah.recurrence` | RF39: datas do agendamento recorrente |

```sh
uv run pytest
uv run ruff check .
uv run ruff format --check .
```
