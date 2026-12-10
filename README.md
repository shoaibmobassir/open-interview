# OpenInterview

**The open-source gym for job interviews.**

Practice realistic interviews, get evidence-grounded feedback, and improve through prescribed drills — without paying for another mock-interview SaaS. Built for students and early-career professionals who can solve problems offline but freeze, ramble, or fail to defend their own resume under pressure.

See [`docs/PRODUCT.md`](./docs/PRODUCT.md) for research → decisions, [`AUDIT.md`](./AUDIT.md) for the rewrite rationale, and [`docs/CUSTOMER_REVIEW.md`](./docs/CUSTOMER_REVIEW.md) for an honest customer/OSS quality pass.

## Improvement loop

1. **Insights (optional)** — paste a company JD → topics, question types, company profile signals, and a day-by-day prep roadmap; jump into the matching pack.
2. **Setup** — pick a role (interview pack syncs automatically), Learn / Drill / Mock, resume + JD, LLM + voice.
3. **Room** — adaptive interviewer (probe, clarify, escalate, advance). Mock never hints; Learn may coach structure.
4. **Debrief** — quotes from your answers, separate technical vs communication scores, 3 drills.
5. **Skills** — local skill memory + spaced follow-up practice.

## Providers (BYOK)

| Layer | Options |
|---|---|
| LLM | **DeepSeek**, **OpenRouter**, Groq, OpenAI, Ollama, **mock** |
| STT | Deepgram, Cartesia, ElevenLabs, mock |
| TTS | Deepgram, Cartesia, ElevenLabs, mock |
| Resume | basic (pdfplumber), **Docling** (in Docker), NVIDIA parse |

### Model catalog (verified 2026-12-10)

Defaults avoid dead IDs. Live check: `GET /api/models` (optional `?live=true` with an OpenRouter key).

| Provider | Prefer | Do not use as default |
|---|---|---|
| OpenRouter | `deepseek/deepseek-v4.1-flash-1017`, `openai/gpt-6.2-sol`, `google/gemini-4-hydrogen` | `google/gemini-2.0-flash-001` (**missing**) |
| OpenAI | `gpt-6.2-sol`, `gpt-6-luna`, `gpt-6.2-astra` | `gpt-4o` / `gpt-4o-mini` as primary |
| Ollama | `qwen3.5`, `qwen3.8`, `gemma4`, `llama4` | `llama3.2` / `qwen2.5` as primary |

## Quick start — Docker (recommended)

```bash
cp .env.example .env   # optional keys
docker compose up --build
```

- App API (+ Docling by default + built UI static): http://127.0.0.1:8789
- Vite dev UI: http://127.0.0.1:5173

Faster slim image without Docling (pdfplumber only):

```bash
WITH_DOCLING=0 docker compose up --build
```

Mock mode needs zero keys. Point Ollama at the host with `OLLAMA_BASE_URL=http://host.docker.internal:11434` on macOS/Windows.

## Quick start — local

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# optional: pip install 'docling>=2.0.0'
cp ../.env.example ../.env
PYTHONPATH=. uvicorn app.main:app --reload --port 8789

# other terminal
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173 — mock mode needs zero keys.

```bash
cd backend && . .venv/bin/activate && PYTHONPATH=. pytest -q
```

## Interview Packs

Community-extensible YAML under [`interview-packs/`](./interview-packs/):

- Folder packs (`pack.yaml`) plus compact entries in `catalog.yaml` (AI, ML, campus HR, system design, …)
- Role presets map 1:1 to a primary pack (e.g. **AI Engineer** → `ai-engineer`)

Add a folder with `pack.yaml` or a catalog entry and open a PR. Original practice content only; no leaked company questions.

## Useful references (patterns, not clones)

- [Open WebUI](https://github.com/open-webui/open-webui) — BYOK + Ollama UX
- [LibreChat](https://github.com/danny-avila/LibreChat) — multi-provider model picker
- [Docling](https://github.com/docling-project/docling) — open document parse
- [LiteLLM](https://github.com/BerriAI/litellm) — one router for many LLM backends

## License

MIT for the application. Pack content defaults to CC BY 4.0 as declared in each pack file.
