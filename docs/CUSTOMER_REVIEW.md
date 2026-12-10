# Customer & OSS review (Dec 2026)

Reviewed as a first-time user who clones the repo on a Saturday afternoon and as someone who opens issues on GitHub when README lies.

## What works

- **Mock path is honest** — zero-key practice still runs; that is table stakes for OSS interview tools.
- **BYOK is clear** — keys travel with the session request; no fake “free forever cloud LLM”.
- **Role ↔ pack alignment** — choosing AI Engineer selects the AI Engineer pack (and vice versa). Shared packs (resume defence, behavioral, campus HR, system design) stay available without dumping 20+ chips on screen.
- **Setup UI** — selects instead of a wall of toggle buttons; less “demo dashboard”, more “start practicing”.
- **Docker** — API image includes Docling; compose brings API + Vite. One `docker compose up --build` story.
- **Model catalog** — `/api/models` documents verified IDs; dead OpenRouter slug `google/gemini-2.0-flash-001` removed after live catalog check.

## What would get roasted in public

1. **Pack depth varies** — folder packs have rich banks; many catalog packs synthesize from topic templates. Now labelled *curated* vs *starter* in the API and Setup.
2. **Voice quality ≠ SaaS** — Cartesia/Deepgram/ElevenLabs work when keyed; mock STT/TTS is text-only. Do not market “voice interviewer” without saying BYOK.
3. **LLM quality is the user’s bill** — the offline report is a labelled signal check that no longer rewards length; real coaching needs a real model. Stated in the README hero and on the report.
4. **Ollama in Docker** — needs host networking / `host.docker.internal`; first-time users will file “Ollama not found” issues. Documented in README; keep it loud.
5. **No auth / multi-user** — local skill memory is per `user_id=local`. Fine for v1; say so so nobody expects team analytics.

## Ship bar for a public launch

- [x] Dead model IDs removed from defaults
- [x] Docker compose path
- [x] Role/pack sync in Setup
- [ ] One golden screenshot GIF of Learn → Room → Report
- [x] CONTRIBUTING.md with pack authoring template
- [x] CI: pytest + frontend typecheck on PR (`.github/workflows/ci.yml`)

## Verdict

Good enough to dogfood and invite early contributors **if** README honesty holds. Not yet “drop-in replacement for Interviewing.io” — and claiming that would invite the brutal part of OSS. Stay the gym, not the coach-for-hire.
