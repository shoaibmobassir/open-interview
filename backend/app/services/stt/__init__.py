from __future__ import annotations

from app.config import Settings
from app.models import SttProvider
from app.services.stt.base import SttResult, transcribe_audio


def available_stt(settings: Settings) -> dict[str, bool]:
    return {
        "mock": True,
        "deepgram": bool(settings.deepgram_api_key),
        "cartesia": bool(settings.cartesia_api_key),
        "elevenlabs": bool(settings.elevenlabs_api_key),
    }


async def transcribe(
    settings: Settings,
    provider: SttProvider,
    audio: bytes,
    filename: str = "answer.webm",
    mime_type: str = "audio/webm",
) -> SttResult:
    return await transcribe_audio(settings, provider, audio, filename=filename, mime_type=mime_type)


__all__ = ["available_stt", "transcribe", "SttResult", "SttProvider"]
