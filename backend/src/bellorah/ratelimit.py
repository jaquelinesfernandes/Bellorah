"""Limite de pedidos por endereço IP, por hora.

Só funciona atrás de um proxy que escreva o endereço de quem acessa em X-Forwarded-For.
O painel repassa o cabeçalho como o recebe, então sem esse proxy ele poderia ser forjado:
por isso o limite vem desligado (CLIENT_IP_BEHIND_PROXY).
"""

from datetime import timedelta

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import text

WINDOW = timedelta(hours=1)


def _client_ip(request: Request) -> str | None:
    if not request.app.state.settings.client_ip_behind_proxy:
        return None
    # O último item é o que o proxy acrescentou; os anteriores vêm de quem pediu.
    forwarded = request.headers.get("x-forwarded-for", "")
    return forwarded.split(",")[-1].strip() or None


def per_ip(action: str, limit: int):
    def check(request: Request) -> None:
        address = _client_ip(request)
        if address is None:
            return
        values = {"bucket": f"{action}:{address[:64]}", "window": WINDOW}
        with request.app.state.engine.begin() as connection:
            connection.execute(
                text("select pg_advisory_xact_lock(hashtextextended(:bucket, 1))"), values
            )
            connection.execute(
                text("delete from rate_hits where bucket = :bucket and at <= now() - :window"),
                values,
            )
            used = connection.execute(
                text("select count(*) from rate_hits where bucket = :bucket"), values
            ).scalar_one()
            if used < limit:
                connection.execute(text("insert into rate_hits (bucket) values (:bucket)"), values)
        if used >= limit:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS, "Muitos pedidos. Tente de novo mais tarde."
            )

    return Depends(check)
