from __future__ import annotations

import httpx

from app.config import Settings

# Verified against OpenRouter /api/v1/models on Dec 10, 2026.
# Broken / missing: google/gemini-2.0-flash-001
# Prefer current frontier IDs over gpt-4o / llama3.2 / qwen2.5 defaults.

LLM_MODEL_CATALOG: dict[str, list[dict[str, str]]] = {
    "mock": [{"id": "mock", "label": "Mock (offline)"}],
    "deepseek": [
        {"id": "deepseek-flash", "label": "DeepSeek V4.1 Flash (deepseek-flash)"},
        {"id": "deepseek-v4-pro", "label": "DeepSeek V4 Pro"},
    ],
    "openrouter": [
        {"id": "openrouter/deepseek/deepseek-v4.1-flash-1017", "label": "DeepSeek V4.1 Flash 1017"},
        {"id": "openrouter/deepseek/deepseek-v4-pro-0813", "label": "DeepSeek V4 Pro 0813"},
        {"id": "openrouter/openai/gpt-6.2-sol", "label": "OpenAI GPT-6.2 Sol"},
        {"id": "openrouter/openai/gpt-6.2-astra", "label": "OpenAI GPT-6.2 Astra"},
        {"id": "openrouter/openai/gpt-6-luna", "label": "OpenAI GPT-6 Luna"},
        {"id": "openrouter/google/gemini-4-hydrogen", "label": "Google Gemini 4 Hydrogen"},
        {"id": "openrouter/google/gemini-4-neon", "label": "Google Gemini 4 Neon"},
        {"id": "openrouter/anthropic/claude-sonnet-5.5", "label": "Claude Sonnet 5.5"},
        {"id": "openrouter/anthropic/claude-haiku-5.5", "label": "Claude Haiku 5.5"},
        {"id": "openrouter/meta-llama/llama-4-scout", "label": "Meta Llama 4 Scout"},
        {"id": "openrouter/qwen/qwen3.8-flash", "label": "Qwen3.8 Flash"},
    ],
    "groq": [
        {"id": "llama-3.3-70b-versatile", "label": "Llama 3.3 70B Versatile"},
        {"id": "llama-3.1-8b-instant", "label": "Llama 3.1 8B Instant"},
        {"id": "openai/gpt-oss-20b", "label": "GPT-OSS 20B"},
        {"id": "openai/gpt-oss-120b", "label": "GPT-OSS 120B"},
    ],
    "openai": [
        {"id": "gpt-6.2-sol", "label": "GPT-6.2 Sol (recommended)"},
        {"id": "gpt-6-luna", "label": "GPT-6 Luna (fast)"},
        {"id": "gpt-6.2-astra", "label": "GPT-6.2 Astra (flagship)"},
        {"id": "gpt-4.1-mini", "label": "GPT-4.1 mini (legacy)"},
    ],
    "ollama": [
        {"id": "qwen3.5", "label": "Qwen 3.5"},
        {"id": "qwen3.8", "label": "Qwen 3.8"},
        {"id": "gemma4", "label": "Gemma 4"},
        {"id": "llama4", "label": "Llama 4"},
        {"id": "mistral-small", "label": "Mistral Small"},
    ],
}

# Role id → primary interview pack id (must match ROLE_PRESETS + catalog/folder packs).
ROLE_TO_PACK: dict[str, str] = {
    "software-engineer": "backend-fresher-theory",
    "backend-engineer": "backend-fresher-theory",
    "frontend-engineer": "frontend-engineer",
    "fullstack-engineer": "fullstack-engineer",
    "ai-engineer": "ai-engineer",
    "ml-engineer": "ml-engineer",
    "data-scientist": "data-scientist",
    "data-analyst": "data-analyst",
    "data-engineer": "data-engineer",
    "devops-engineer": "devops-sre",
    "security-engineer": "security-engineer",
    "cloud-engineer": "cloud-engineer",
    "mobile-engineer": "mobile-engineer",
    "sdet": "qa-sdet",
    "product-manager": "product-manager",
    "product-designer": "product-designer",
    "consultant": "consulting-case",
    "solutions-engineer": "sales-solutions",
    "embedded-engineer": "embedded-engineer",
    "research-scientist": "research-scientist",
    "campus-candidate": "campus-technical",
    "other": "custom-other",
}

PACK_TO_ROLE: dict[str, str] = {pack: role for role, pack in ROLE_TO_PACK.items()}
# Shared packs map to the closest role for UI sync.
PACK_TO_ROLE.update(
    {
        "resume-defence": "software-engineer",
        "behavioral-star": "campus-candidate",
        "campus-hr": "campus-candidate",
        "system-design": "software-engineer",
        "backend-fresher-theory": "backend-engineer",
        "ai-screen": "campus-candidate",
        "ai-assisted-coding": "software-engineer",
    }
)

SHARED_PACKS = ["resume-defence", "behavioral-star", "ai-screen", "ai-assisted-coding", "campus-hr", "system-design"]


def packs_for_role(role_id: str) -> dict[str, list[str]]:
    primary = ROLE_TO_PACK.get(role_id, "custom-other")
    return {"primary": [primary], "shared": SHARED_PACKS, "all_for_role": [primary, *SHARED_PACKS]}


async def live_openrouter_models(settings: Settings, limit: int = 24) -> list[dict[str, str]]:
    """Prefer live OpenRouter catalog when a key is present; otherwise static list."""
    key = settings.openrouter_api_key
    if not key:
        return LLM_MODEL_CATALOG["openrouter"]
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                "https://openrouter.ai/api/v1/models",
                headers={"Authorization": f"Bearer {key}"},
            )
            response.raise_for_status()
            payload = response.json()
    except Exception:
        return LLM_MODEL_CATALOG["openrouter"]

    preferred = [
        "deepseek/deepseek-v4.1-flash-1017",
        "deepseek/deepseek-v4-pro-0813",
        "openai/gpt-6.2-sol",
        "openai/gpt-6.2-astra",
        "openai/gpt-6-luna",
        "google/gemini-4-hydrogen",
        "google/gemini-4-neon",
        "anthropic/claude-sonnet-5.5",
        "anthropic/claude-haiku-5.5",
        "meta-llama/llama-4-scout",
        "qwen/qwen3.8-flash",
    ]
    by_id = {m.get("id"): m for m in payload.get("data") or [] if m.get("id")}
    out: list[dict[str, str]] = []
    for mid in preferred:
        if mid in by_id:
            name = by_id[mid].get("name") or mid
            out.append({"id": f"openrouter/{mid}", "label": name})
    for mid, meta in by_id.items():
        if len(out) >= limit:
            break
        if any(mid.startswith(p) for p in ("openai/", "google/", "anthropic/", "deepseek/", "qwen/", "meta-llama/")):
            full = f"openrouter/{mid}"
            if any(x["id"] == full for x in out):
                continue
            if ":batch" in mid or ":tee" in mid:
                continue
            out.append({"id": full, "label": meta.get("name") or mid})
    return out or LLM_MODEL_CATALOG["openrouter"]
