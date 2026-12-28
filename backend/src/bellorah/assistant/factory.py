"""Monta o assistente e a transcrição a partir da configuração."""

from dataclasses import dataclass

import anthropic

from bellorah.assistant.agent import Assistant
from bellorah.assistant.transcription import Transcriber
from bellorah.config import Settings


@dataclass(frozen=True)
class Ai:
    assistant: Assistant
    transcriber: Transcriber | None


def build(settings: Settings) -> Ai | None:
    if not settings.anthropic_api_key:
        return None
    # Tempo curto: a conversa fica travada no banco enquanto o modelo responde.
    client = anthropic.Anthropic(api_key=settings.anthropic_api_key, timeout=20, max_retries=1)
    assistant = Assistant(
        client, settings.ai_model, settings.ai_daily_limit, settings.ai_daily_limit_per_phone
    )
    transcriber = None
    if settings.groq_api_key:
        transcriber = Transcriber(settings.groq_api_key, settings.transcription_model)
    return Ai(assistant, transcriber)
