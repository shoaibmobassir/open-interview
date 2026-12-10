"""Test isolation: never touch the developer's real data/ folder or .env keys."""

import os
import tempfile

_TMP = tempfile.mkdtemp(prefix="openinterview-test-")
os.environ["DATA_DIR"] = _TMP
# Force offline providers regardless of the developer's .env.
for key in (
    "DEEPSEEK_API_KEY",
    "OPENROUTER_API_KEY",
    "GROQ_API_KEY",
    "OPENAI_API_KEY",
    "LLM_API_KEY",
    "DEEPGRAM_API_KEY",
    "CARTESIA_API_KEY",
    "ELEVENLABS_API_KEY",
    "NVIDIA_API_KEY",
):
    os.environ[key] = ""
