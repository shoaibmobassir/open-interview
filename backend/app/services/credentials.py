from __future__ import annotations

from dataclasses import dataclass, field

from app.config import Settings


@dataclass
class ProviderCredentials:
    """Per-request BYOK overrides. Empty strings mean fall back to server env."""

    deepseek_api_key: str = ""
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    deepgram_api_key: str = ""
    cartesia_api_key: str = ""
    elevenlabs_api_key: str = ""
    nvidia_api_key: str = ""
    llm_model: str = ""
    evaluator_model: str = ""
    ollama_base_url: str = ""

    def merged_settings(self, settings: Settings) -> Settings:
        data = settings.model_dump()
        mapping = {
            "deepseek_api_key": self.deepseek_api_key,
            "openrouter_api_key": self.openrouter_api_key,
            "groq_api_key": self.groq_api_key,
            "openai_api_key": self.openai_api_key,
            "deepgram_api_key": self.deepgram_api_key,
            "cartesia_api_key": self.cartesia_api_key,
            "elevenlabs_api_key": self.elevenlabs_api_key,
            "nvidia_api_key": self.nvidia_api_key,
            "interviewer_model": self.llm_model,
            "evaluator_model": self.evaluator_model or self.llm_model,
            "ollama_base_url": self.ollama_base_url,
        }
        if not settings.allow_client_base_url:
            mapping.pop("ollama_base_url")
        for key, value in mapping.items():
            if value:
                data[key] = value
        # Also fill legacy llm_api_key for groq/openai single-key paths
        if self.groq_api_key:
            data["llm_api_key"] = self.groq_api_key
            data["llm_base_url"] = "https://api.groq.com/openai/v1"
        elif self.openai_api_key:
            data["llm_api_key"] = self.openai_api_key
            data["llm_base_url"] = "https://api.openai.com/v1"
        return Settings(**data)


@dataclass
class RuntimeKeys:
    """Session-scoped credentials kept in memory only."""

    creds: ProviderCredentials = field(default_factory=ProviderCredentials)
