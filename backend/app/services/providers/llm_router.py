from __future__ import annotations

import json
import re
from enum import Enum
from typing import Any

from app.config import Settings


class LlmProvider(str, Enum):
    mock = "mock"
    deepseek = "deepseek"
    openrouter = "openrouter"
    groq = "groq"
    openai = "openai"
    ollama = "ollama"


class LlmRole(str, Enum):
    interviewer = "interviewer"
    evaluator = "evaluator"


DEFAULT_MODELS: dict[LlmProvider, dict[str, str]] = {
    LlmProvider.deepseek: {
        "interviewer": "deepseek-flash",
        "evaluator": "deepseek-v4-pro",
    },
    LlmProvider.openrouter: {
        "interviewer": "openrouter/deepseek/deepseek-v4.1-flash-1017",
        "evaluator": "openrouter/deepseek/deepseek-v4-pro-0813",
    },
    LlmProvider.groq: {
        "interviewer": "groq/openai/gpt-oss-20b",
        "evaluator": "groq/openai/gpt-oss-120b",
    },
    LlmProvider.openai: {
        "interviewer": "gpt-6.2-sol",
        "evaluator": "gpt-6.2-astra",
    },
    LlmProvider.ollama: {
        "interviewer": "ollama/qwen3.5:9b",
        "evaluator": "ollama/qwen3.5:9b",
    },
    LlmProvider.mock: {
        "interviewer": "mock",
        "evaluator": "mock",
    },
}


def available_llm(settings: Settings) -> dict[str, bool]:
    return {
        "mock": True,
        "deepseek": bool(settings.deepseek_api_key),
        "openrouter": bool(settings.openrouter_api_key),
        "groq": bool(settings.groq_api_key or (settings.llm_api_key and "groq" in settings.llm_base_url)),
        "openai": bool(settings.openai_api_key or (settings.llm_api_key and "openai.com" in settings.llm_base_url)),
        "ollama": True,  # local; may fail at call time if daemon down
    }


def resolve_model(
    settings: Settings,
    provider: LlmProvider,
    role: LlmRole,
    override: str | None = None,
) -> str:
    if override:
        return override
    if provider == LlmProvider.groq and settings.llm_model and not settings.groq_api_key:
        # Legacy single-key path
        return f"groq/{settings.llm_model}" if not settings.llm_model.startswith("groq/") else settings.llm_model
    if role == LlmRole.interviewer and settings.interviewer_model:
        return settings.interviewer_model
    if role == LlmRole.evaluator and settings.evaluator_model:
        return settings.evaluator_model
    return DEFAULT_MODELS[provider][role.value]


def _extract_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Model did not return JSON")
    return json.loads(text[start : end + 1])


def _litellm_kwargs(settings: Settings, provider: LlmProvider, model: str) -> dict[str, Any]:
    kwargs: dict[str, Any] = {"model": model}
    if provider == LlmProvider.deepseek:
        kwargs["api_key"] = settings.deepseek_api_key
        kwargs["api_base"] = "https://api.deepseek.com"
        # LiteLLM expects deepseek/ prefix for native routing when using api_base
        if not model.startswith("deepseek/"):
            kwargs["model"] = f"deepseek/{model}"
    elif provider == LlmProvider.openrouter:
        kwargs["api_key"] = settings.openrouter_api_key
        if not model.startswith("openrouter/"):
            kwargs["model"] = f"openrouter/{model}"
    elif provider == LlmProvider.groq:
        key = settings.groq_api_key or settings.llm_api_key
        kwargs["api_key"] = key
        if not model.startswith("groq/"):
            kwargs["model"] = f"groq/{model}"
    elif provider == LlmProvider.openai:
        kwargs["api_key"] = settings.openai_api_key or settings.llm_api_key
    elif provider == LlmProvider.ollama:
        kwargs["api_base"] = settings.ollama_base_url
        if not model.startswith("ollama/"):
            kwargs["model"] = f"ollama/{model}"
    return kwargs


def chat_text(
    settings: Settings,
    *,
    provider: LlmProvider,
    role: LlmRole,
    messages: list[dict[str, str]],
    model_override: str | None = None,
    temperature: float = 0.4,
    raise_on_error: bool = False,
) -> str | None:
    """Return assistant text, or None when using mock / no keys.

    When raise_on_error=True (provider checks), failures surface as ValueError
    instead of silently falling back to mock behaviour.
    """
    if provider == LlmProvider.mock:
        return None
    if not available_llm(settings).get(provider.value, False) and provider != LlmProvider.ollama:
        if raise_on_error:
            raise ValueError(f"No API key configured for {provider.value}.")
        return None

    model = resolve_model(settings, provider, role, model_override)
    try:
        from litellm import completion

        response = completion(
            messages=messages,
            temperature=temperature,
            timeout=settings.llm_timeout_seconds,
            num_retries=1,
            **_litellm_kwargs(settings, provider, model),
        )
        text = (response.choices[0].message.content or "").strip()
        if raise_on_error and not text:
            raise ValueError(f"{provider.value} returned an empty response.")
        return text or None
    except ValueError:
        raise
    except Exception as exc:
        if raise_on_error:
            raise ValueError(f"{provider.value} call failed: {exc}") from exc
        return None


def chat_json(
    settings: Settings,
    *,
    provider: LlmProvider,
    role: LlmRole,
    messages: list[dict[str, str]],
    model_override: str | None = None,
    temperature: float = 0.2,
) -> dict[str, Any] | None:
    text = chat_text(
        settings,
        provider=provider,
        role=role,
        messages=messages,
        model_override=model_override,
        temperature=temperature,
    )
    if not text:
        return None
    try:
        payload = _extract_json(text)
        return payload if isinstance(payload, dict) else None
    except Exception:
        return None
