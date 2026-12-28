"""O dono conecta a própria conta do Mercado Pago e define o sinal."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import text

from bellorah.accounts.routes import Db, Owner
from bellorah.db import tenant
from bellorah.payments.mercadopago import PaymentError

router = APIRouter()


class SettingsIn(BaseModel):
    deposit_percent: Annotated[int, Field(ge=0, le=100)]
    # Vazio mantém o token já gravado.
    access_token: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class SettingsOut(BaseModel):
    connected: bool
    deposit_percent: int


def _current(connection) -> SettingsOut:
    percent = connection.execute(
        text("select deposit_percent from payment_accounts")
    ).scalar_one_or_none()
    return SettingsOut(connected=percent is not None, deposit_percent=percent or 0)


@router.get("/payments/settings")
def read(identity: Owner, engine: Db) -> SettingsOut:
    with tenant(engine, identity.company_id) as connection:
        return _current(connection)


@router.put("/payments/settings")
def write(data: SettingsIn, identity: Owner, engine: Db, request: Request) -> SettingsOut:
    payments = request.app.state.payments
    if not payments.configured:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Pagamento não configurado.")
    token = None
    if data.access_token:
        try:
            payments.gateway.check(data.access_token)
        except PaymentError:
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT, "O Mercado Pago recusou o token."
            ) from None
        token = payments.encrypt(data.access_token)
    values = {"company": identity.company_id, "token": token, "percent": data.deposit_percent}
    with tenant(engine, identity.company_id) as connection:
        if token:
            connection.execute(
                text("""
                    insert into payment_accounts (company_id, access_token, deposit_percent)
                    values (:company, :token, :percent)
                    on conflict (company_id) do update
                        set access_token = :token, deposit_percent = :percent
                """),
                values,
            )
        else:
            updated = connection.execute(
                text("update payment_accounts set deposit_percent = :percent"), values
            )
            if not updated.rowcount:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT, "Informe o token do Mercado Pago."
                )
        return _current(connection)
