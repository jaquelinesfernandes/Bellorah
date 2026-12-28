"""Único ponto que conhece a API do Mercado Pago (decisão 0012)."""

from datetime import datetime
from typing import Any

import httpx

API = "https://api.mercadopago.com"


class PaymentError(Exception):
    pass


class MercadoPago:
    def __init__(self, http: httpx.Client | None = None, api: str = API) -> None:
        self._api = api
        self._http = http or httpx.Client(timeout=10)

    def _request(self, method: str, path: str, token: str, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {token}"} | kwargs.pop("headers", {})
        try:
            response = self._http.request(method, f"{self._api}{path}", headers=headers, **kwargs)
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise PaymentError(type(error).__name__) from None

    def check(self, token: str) -> None:
        self._request("GET", "/users/me", token)

    def create_pix(
        self,
        token: str,
        amount_cents: int,
        description: str,
        payer_email: str,
        expires_at: datetime,
        key: str,
    ) -> tuple[str, str]:
        """Devolve o identificador do pagamento e o "Pix copia e cola"."""
        data = self._request(
            "POST",
            "/v1/payments",
            token,
            headers={"X-Idempotency-Key": key},
            json={
                "transaction_amount": amount_cents / 100,
                "description": description,
                "payment_method_id": "pix",
                "payer": {"email": payer_email},
                "date_of_expiration": expires_at.isoformat(timespec="milliseconds"),
            },
        )
        try:
            return str(data["id"]), data["point_of_interaction"]["transaction_data"]["qr_code"]
        except (KeyError, TypeError):
            raise PaymentError("resposta inesperada") from None

    def status(self, token: str, payment_id: str) -> str:
        return str(self._request("GET", f"/v1/payments/{payment_id}", token).get("status"))
