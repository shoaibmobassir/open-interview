from __future__ import annotations

from app.config import Settings
from app.models import TtsProvider
from app.services.tts.base import TtsResult, synthesize


def available_tts(settings: Settings) -> dict[str, bool]:
    return {
        "mock": True,
        "deepgram": bool(settings.deepgram_api_key),
        "cartesia": bool(settings.cartesia_api_key),
        "elevenlabs": bool(settings.elevenlabs_api_key),
    }


async def speak(
    settings: Settings,
    provider: TtsProvider,
    text: str,
) -> TtsResult:
    return await synthesize(settings, provider, text)


__all__ = ["available_tts", "speak", "TtsResult", "TtsProvider"]
