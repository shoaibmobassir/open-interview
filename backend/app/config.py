from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=("../.env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "OpenInterview"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    data_dir: str = "data"

    # Legacy OpenAI-compatible single endpoint (Groq default)
    llm_api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"

    # Multi-provider LLM keys
    deepseek_api_key: str = ""
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    nvidia_api_key: str = ""
    nvidia_parse_url: str = "https://integrate.api.nvidia.com/v1"
    ollama_base_url: str = "http://127.0.0.1:11434"
    default_resume_parser: str = "basic"
    interviewer_model: str = ""
    evaluator_model: str = ""
    default_llm_provider: str = "mock"
    llm_timeout_seconds: float = 60.0

    # Let the browser override the Ollama base URL. Keep True for local use; set False
    # when the API is reachable by others, or callers can make the server fetch any URL.
    allow_client_base_url: bool = True

    # Voice providers — BYOK
    deepgram_api_key: str = ""
    cartesia_api_key: str = ""
    cartesia_version: str = "2026-08-14"
    cartesia_voice_id: str = "db6b0ed5-d5d3-463d-ae85-518a07d3c2b4"
    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = "JBFqnCBsd6RMkjVDRZzb"

    default_stt_provider: str = "mock"
    default_tts_provider: str = "mock"

    @property
    def origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
