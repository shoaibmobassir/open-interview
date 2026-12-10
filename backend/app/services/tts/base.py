from __future__ import annotations

import io
import math
import struct
import wave
from dataclasses import dataclass

import httpx

from app.config import Settings
from app.models import TtsProvider


@dataclass
class TtsResult:
    audio: bytes
    mime_type: str
    provider: str


def _mock_wav(text: str, sample_rate: int = 22050) -> bytes:
    """Generate a short tone patterned by text length so the UI can play something without keys."""
    duration = min(2.5 + len(text) * 0.012, 8.0)
    frequency = 220.0
    n_samples = int(sample_rate * duration)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            # Soft envelope so it isn't a harsh beep.
            env = min(1.0, i / (sample_rate * 0.05), (n_samples - i) / (sample_rate * 0.08))
            sample = int(12000 * env * math.sin(2 * math.pi * frequency * (i / sample_rate)))
            frames += struct.pack("<h", sample)
        wf.writeframes(frames)
    return buf.getvalue()


async def synthesize(settings: Settings, provider: TtsProvider, text: str) -> TtsResult:
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Nothing to speak")

    if provider == TtsProvider.mock:
        return TtsResult(audio=_mock_wav(cleaned), mime_type="audio/wav", provider="mock")

    if provider == TtsProvider.deepgram:
        return await _deepgram(settings, cleaned)
    if provider == TtsProvider.cartesia:
        return await _cartesia(settings, cleaned)
    if provider == TtsProvider.elevenlabs:
        return await _elevenlabs(settings, cleaned)
    raise ValueError(f"Unsupported TTS provider: {provider}")


async def _deepgram(settings: Settings, text: str) -> TtsResult:
    if not settings.deepgram_api_key:
        raise ValueError("DEEPGRAM_API_KEY is not configured")
    url = "https://api.deepgram.com/v1/speak?model=aura-2-thalia-en&encoding=mp3"
    headers = {
        "Authorization": f"Token {settings.deepgram_api_key}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, headers=headers, json={"text": text[:2000]})
        response.raise_for_status()
        return TtsResult(audio=response.content, mime_type="audio/mpeg", provider="deepgram")


async def _cartesia(settings: Settings, text: str) -> TtsResult:
    if not settings.cartesia_api_key:
        raise ValueError("CARTESIA_API_KEY is not configured")
    headers = {
        "Authorization": f"Bearer {settings.cartesia_api_key}",
        "Cartesia-Version": settings.cartesia_version,
        "Content-Type": "application/json",
    }
    payload = {
        "model_id": "sonic-latest",
        "transcript": text,
        "voice": {"id": settings.cartesia_voice_id},
        "language": "en",
        "output_format": {
            "container": "mp3",
            "sample_rate": 44100,
            "bit_rate": 128000,
        },
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post("https://api.cartesia.ai/tts/bytes", headers=headers, json=payload)
        response.raise_for_status()
        return TtsResult(audio=response.content, mime_type="audio/mpeg", provider="cartesia")


async def _elevenlabs(settings: Settings, text: str) -> TtsResult:
    if not settings.elevenlabs_api_key:
        raise ValueError("ELEVENLABS_API_KEY is not configured")
    voice_id = settings.elevenlabs_voice_id
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/stream?output_format=mp3_44100_128"
    headers = {
        "xi-api-key": settings.elevenlabs_api_key,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        return TtsResult(audio=response.content, mime_type="audio/mpeg", provider="elevenlabs")
