"""Sinal do agendamento: cobra, confere e libera o horário não pago.

O horário fica reservado enquanto o Pix está pendente. A confirmação vem da consulta ao
Mercado Pago feita pelo agendador, sem precisar de um endereço público para avisos.
"""

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import UUID

from cryptography.fernet import Fernet
from sqlalchemy import Connection, Engine, text

from bellorah.config import Settings
from bellorah.db import tenant
from bellorah.messaging import outbox
from bellorah.payments.mercadopago import MercadoPago, PaymentError
from bellorah.scheduling import service as agenda
from bellorah.scheduling.schemas import Appointment

# O Mercado Pago exige validade de pelo menos 30 minutos.
DEADLINE = timedelta(minutes=35)
log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Charge:
    id: UUID
    amount_cents: int
    qr_code: str
    expires_at: datetime


def reais(cents: int) -> str:
    return f"R$ {cents / 100:.2f}".replace(".", ",")


class Payments:
    def __init__(self, settings: Settings, gateway: MercadoPago | None = None) -> None:
        self._settings = settings
        self.gateway = gateway or MercadoPago(api=settings.mercadopago_api_url)

    @property
    def configured(self) -> bool:
        return bool(self._settings.encryption_key)

    def encrypt(self, token: str) -> str:
        return Fernet(self._settings.encryption_key).encrypt(token.encode()).decode()

    def _decrypt(self, token: str) -> str:
        return Fernet(self._settings.encryption_key).decrypt(token.encode()).decode()

    def charge(
        self,
        connection: Connection,
        company_id: UUID,
        appointment: Appointment,
        now: datetime | None = None,
    ) -> Charge | None:
        """Cria o Pix do sinal, se o salão cobra. Falha com PaymentError."""
        account = connection.execute(
            text("select access_token, deposit_percent from payment_accounts")
        ).one_or_none()
        if account is None or not account.deposit_percent:
            return None
        amount = round(appointment.price_cents * account.deposit_percent / 100)
        if amount <= 0:
            return None
        if not self.configured:
            raise PaymentError("sem chave de cifragem")
        company = connection.execute(text("select name from companies")).scalar_one()
        expires = (now or datetime.now(UTC)) + DEADLINE
        # A cliente informa só o telefone, e o Mercado Pago exige um e-mail.
        email = f"sinal-{appointment.id}@{self._settings.pix_payer_domain}"
        provider_id, qr_code = self.gateway.create_pix(
            self._decrypt(account.access_token),
            amount,
            f"Sinal - {company}",
            email,
            expires,
            str(appointment.id),
        )
        payment_id = connection.execute(
            text("""
                insert into payments (company_id, appointment_id, amount_cents, provider_id,
                    qr_code, expires_at)
                values (:company, :appointment, :amount, :provider, :qr, :expires)
                returning id
            """),
            {
                "company": company_id,
                "appointment": appointment.id,
                "amount": amount,
                "provider": provider_id,
                "qr": qr_code,
                "expires": expires,
            },
        ).scalar_one()
        return Charge(payment_id, amount, qr_code, expires)

    def settle(self, engine: Engine, company_id: UUID, now: datetime) -> None:
        """Confere os Pix pendentes, um por transação."""
        with tenant(engine, company_id) as connection:
            pending = (
                connection.execute(text("select id from payments where status = 'pending'"))
                .scalars()
                .all()
            )
        for payment_id in pending:
            try:
                with tenant(engine, company_id) as connection:
                    self._settle_one(connection, company_id, payment_id, now)
            except PaymentError as error:
                # Sem resposta do Mercado Pago nada muda: pode já ter sido pago.
                log.warning("Falha ao conferir o pagamento %s: %s", payment_id, error)

    def _settle_one(
        self, connection: Connection, company_id: UUID, payment_id: UUID, now: datetime
    ) -> None:
        row = connection.execute(
            text("""
                select y.*, a.status as appointment_status, a.source, c.phone
                from payments y
                join appointments a on a.id = y.appointment_id
                join customers c on c.id = a.customer_id
                where y.id = :id and y.status = 'pending' for update of y skip locked
            """),
            {"id": payment_id},
        ).one_or_none()
        if row is None:
            return
        token = connection.execute(text("select access_token from payment_accounts")).scalar_one()
        status = self.gateway.status(self._decrypt(token), row.provider_id)
        if status == "approved":
            self._set(connection, payment_id, "paid")
            # Quem marcou pelo link não abriu conversa: a Meta não deixa enviar texto livre.
            if row.source != "web" and outbox.wants_messages(connection, row.phone):
                message = {"type": "text", "body": "Sinal recebido. Horário garantido!"}
                outbox.add(connection, company_id, row.phone, message, now)
        elif now >= row.expires_at:
            self._set(connection, payment_id, "expired")
            if row.appointment_status == "booked":
                cancelled = agenda.cancel(connection, row.appointment_id)
                outbox.notify(connection, company_id, cancelled, "cancelled")

    @staticmethod
    def _set(connection: Connection, payment_id: UUID, status: str) -> None:
        connection.execute(
            text("update payments set status = :status where id = :id"),
            {"status": status, "id": payment_id},
        )
