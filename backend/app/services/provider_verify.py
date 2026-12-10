"""Live provider checks — fail closed when a non-mock provider is selected."""

from __future__ import annotations

from typing import Any

from app.config import Settings
from app.services.providers.llm_router import LlmProvider, LlmRole, chat_text, resolve_model


def verify_llm(
    settings: Settings,
    *,
    provider: LlmProvider,
    model_override: str = "",
) -> dict[str, Any]:
    if provider == LlmProvider.mock:
        return {
            "ok": True,
            "provider": "mock",
            "model": "mock",
            "message": "Mock LLM ready (offline — no network call).",
        }

    model = resolve_model(settings, provider, LlmRole.interviewer, model_override or None)
    text = chat_text(
        settings,
        provider=provider,
        role=LlmRole.interviewer,
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly the two letters OK and nothing else.",
            }
        ],
        model_override=model_override or None,
        temperature=0,
        raise_on_error=True,
    )
    return {
        "ok": True,
        "provider": provider.value,
        "model": model,
        "message": f"{provider.value} responded.",
        "sample": (text or "")[:120],
    }


def verify_voice_key(
    settings: Settings,
    *,
    kind: str,
    provider: str,
) -> dict[str, Any]:
    """Ensure a non-mock voice provider has a key present."""
    if provider == "mock":
        return {"ok": True, "kind": kind, "provider": "mock", "message": f"Mock {kind} ready."}

    key_map = {
        "deepgram": settings.deepgram_api_key,
        "cartesia": settings.cartesia_api_key,
        "elevenlabs": settings.elevenlabs_api_key,
    }
    if provider not in key_map:
        raise ValueError(f"Unknown {kind} provider: {provider}")
    if not key_map[provider]:
        raise ValueError(f"Add an API key for {provider} ({kind}) before continuing.")
    return {
        "ok": True,
        "kind": kind,
        "provider": provider,
        "message": f"{provider} {kind} key present.",
    }
