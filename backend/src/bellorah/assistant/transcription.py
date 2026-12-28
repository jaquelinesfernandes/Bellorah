"""Transcrição de áudio (decisão 0011). O áudio fica só na memória, nunca é gravado."""

import httpx

URL = "https://api.groq.com/openai/v1/audio/transcriptions"


class Transcriber:
    def __init__(self, api_key: str, model: str, http: httpx.Client | None = None) -> None:
        self._api_key, self._model = api_key, model
        self._http = http or httpx.Client(timeout=20)

    def transcribe(self, audio: bytes, mime_type: str) -> str:
        # O WhatsApp manda voz em OGG/Opus; o nome do arquivo informa o formato.
        extension = mime_type.split(";")[0].split("/")[-1] or "ogg"
        response = self._http.post(
            URL,
            headers={"Authorization": f"Bearer {self._api_key}"},
            data={"model": self._model, "language": "pt"},
            files={"file": (f"audio.{extension}", audio, mime_type)},
        )
        response.raise_for_status()
        return response.json()["text"].strip()[:1000]
