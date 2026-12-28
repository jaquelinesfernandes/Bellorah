"""Único ponto que conhece o formato da Cloud API da Meta (decisão 0003).

Mensagens internas:
    {"type": "text", "body"}
    {"type": "buttons", "body", "buttons": [[id, título]]}           até 3
    {"type": "list", "body", "button", "rows": [[id, título, descrição]]}  até 10
    {"type": "template", "name", "params": [..], "buttons": [payload, ..]}
"""

from typing import Any

import httpx

GRAPH = "https://graph.facebook.com"
MAX_MEDIA = 5_000_000


class SendError(Exception):
    pass


def _cut(value: str, size: int) -> str:
    return value if len(value) <= size else value[: size - 1] + "…"


def render(message: dict[str, Any]) -> dict[str, Any]:
    kind = message["type"]
    if kind == "text":
        return {"type": "text", "text": {"body": message["body"]}}
    if kind == "template":
        components = [
            {"type": "body", "parameters": [{"type": "text", "text": p} for p in message["params"]]}
        ]
        components += [
            {
                "type": "button",
                "sub_type": "quick_reply",
                "index": str(index),
                "parameters": [{"type": "payload", "payload": payload}],
            }
            for index, payload in enumerate(message.get("buttons", []))
        ]
        return {
            "type": "template",
            "template": {
                "name": message["name"],
                "language": {"code": "pt_BR"},
                "components": components,
            },
        }
    if kind == "buttons":
        action = {
            "buttons": [
                {"type": "reply", "reply": {"id": i, "title": _cut(title, 20)}}
                for i, title in message["buttons"][:3]
            ]
        }
        interactive_type = "button"
    else:
        rows = [
            {"id": i, "title": _cut(title, 24)}
            | ({"description": _cut(description, 72)} if description else {})
            for i, title, description in message["rows"][:10]
        ]
        action = {"button": _cut(message["button"], 20), "sections": [{"rows": rows}]}
        interactive_type = "list"
    return {
        "type": "interactive",
        "interactive": {
            "type": interactive_type,
            "body": {"text": message["body"]},
            "action": action,
        },
    }


class MetaClient:
    def __init__(self, api_version: str, http: httpx.Client | None = None) -> None:
        self._base = f"{GRAPH}/{api_version}"
        self._http = http or httpx.Client(timeout=10)

    def _request(self, method: str, path: str, token: str, **kwargs: Any) -> None:
        try:
            response = self._http.request(
                method,
                f"{self._base}/{path}",
                headers={"Authorization": f"Bearer {token}"},
                **kwargs,
            )
        except httpx.HTTPError as error:
            raise SendError(type(error).__name__) from None
        if response.is_error:
            raise SendError(f"HTTP {response.status_code}")

    def check_number(self, phone_number_id: str, token: str) -> None:
        """Confirma que o token tem acesso ao número, antes de vinculá-lo a uma empresa."""
        self._request("GET", phone_number_id, token)

    def download_media(self, media_id: str, token: str) -> tuple[bytes, str]:
        """Devolve o arquivo recebido e o tipo dele."""
        headers = {"Authorization": f"Bearer {token}"}
        try:
            info = self._http.get(f"{self._base}/{media_id}", headers=headers)
            info.raise_for_status()
            data = info.json()
            url = httpx.URL(data["url"])
            # O token só vai para servidores da Meta.
            if url.scheme != "https" or not url.host.endswith((".fbsbx.com", ".facebook.com")):
                raise SendError("endereço de mídia inesperado")
            if int(data.get("file_size", 0)) > MAX_MEDIA:
                raise SendError("arquivo grande demais")
            content = self._http.get(url, headers=headers)
            content.raise_for_status()
        except (httpx.HTTPError, KeyError, ValueError) as error:
            raise SendError(type(error).__name__) from None
        if len(content.content) > MAX_MEDIA:
            raise SendError("arquivo grande demais")
        return content.content, data.get("mime_type", "audio/ogg")

    def send(self, phone_number_id: str, token: str, to: str, message: dict[str, Any]) -> None:
        self._request(
            "POST",
            f"{phone_number_id}/messages",
            token,
            json={"messaging_product": "whatsapp", "to": to.lstrip("+"), **render(message)},
        )
