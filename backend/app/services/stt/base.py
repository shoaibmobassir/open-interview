from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.config import Settings
from app.models import SttProvider


@dataclass
class SttResult:
    text: str
    provider: str
    raw: dict | None = None


async def transcribe_audio(
    settings: Settings,
    provider: SttProvider,
    audio: bytes,
    *,
    filename: str,
    mime_type: str,
) -> SttResult:
    if provider == SttProvider.mock:
        # Never invent an answer — mock STT means "type it yourself".
        return SttResult(text="", provider="mock")

    if provider == SttProvider.deepgram:
        return await _deepgram(settings, audio, mime_type)
    if provider == SttProvider.cartesia:
        return await _cartesia(settings, audio, filename)
    if provider == SttProvider.elevenlabs:
        return await _elevenlabs(settings, audio, filename)
    raise ValueError(f"Unsupported STT provider: {provider}")


async def _deepgram(settings: Settings, audio: bytes, mime_type: str) -> SttResult:
    if not settings.deepgram_api_key:
        raise ValueError("DEEPGRAM_API_KEY is not configured")
    url = "https://api.deepgram.com/v1/listen?model=nova-3&smart_format=true"
    headers = {
        "Authorization": f"Token {settings.deepgram_api_key}",
        "Content-Type": mime_type or "audio/webm",
    }
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, headers=headers, content=audio)
        response.raise_for_status()
        data = response.json()
    transcript = (
        data.get("results", {})
        .get("channels", [{}])[0]
        .get("alternatives", [{}])[0]
        .get("transcript", "")
        .strip()
    )
    if not transcript:
        raise ValueError("Deepgram returned an empty transcript")
    return SttResult(text=transcript, provider="deepgram", raw=data)


async def _cartesia(settings: Settings, audio: bytes, filename: str) -> SttResult:
    if not settings.cartesia_api_key:
        raise ValueError("CARTESIA_API_KEY is not configured")
    headers = {
        "Authorization": f"Bearer {settings.cartesia_api_key}",
        "Cartesia-Version": settings.cartesia_version,
    }
    files = {"file": (filename or "answer.webm", audio)}
    data = {"model": "ink-whisper", "language": "en"}
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post("https://api.cartesia.ai/stt", headers=headers, files=files, data=data)
        response.raise_for_status()
        payload = response.json()
    text = (payload.get("text") or payload.get("transcript") or "").strip()
    if not text:
        raise ValueError("Cartesia returned an empty transcript")
    return SttResult(text=text, provider="cartesia", raw=payload)


async def _elevenlabs(settings: Settings, audio: bytes, filename: str) -> SttResult:
    if not settings.elevenlabs_api_key:
        raise ValueError("ELEVENLABS_API_KEY is not configured")
    headers = {"xi-api-key": settings.elevenlabs_api_key}
    files = {"file": (filename or "answer.webm", audio)}
    # Prefer Scribe v3; fall back for older accounts.
    model_ids = ("scribe_v3", "scribe_v2", "scribe_v1")
    payload: dict = {}
    async with httpx.AsyncClient(timeout=120.0) as client:
        last_error: Exception | None = None
        for model_id in model_ids:
            response = await client.post(
                "https://api.elevenlabs.io/v1/speech-to-text",
                headers=headers,
                files=files,
                data={"model_id": model_id},
            )
            if response.status_code < 400:
                payload = response.json()
                break
            last_error = RuntimeError(response.text)
        else:
            raise last_error or RuntimeError("ElevenLabs STT failed")
    text = (payload.get("text") or "").strip()
    if not text:
        raise ValueError("ElevenLabs returned an empty transcript")
    return SttResult(text=text, provider="elevenlabs", raw=payload)
