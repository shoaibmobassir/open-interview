# Audit: original `AI-Interview` → OpenInterview

PM + candidate lens on [shoaibmobassir/AI-Interview](https://github.com/shoaibmobassir/AI-Interview). This rewrite lives at [shoaibmobassir/open-interview](https://github.com/shoaibmobassir/open-interview) and is built from scratch.

## Sanity check — what was broken

| Flaw | Impact | Customer pain |
|---|---|---|
| Hard-coded Windows paths (`C:\Users\ASUS\...`) | App does not run on Mac/Linux or other machines | Clone → crash |
| `main.py` writes `questions.json`; `final.py` reads a different absolute path | Interview loop never sees generated questions | “It generates questions then dies” |
| Ideal answers stored beside questions and never used for coaching | Leaks model answers into the artifact; no scoring | Candidate either cheats or gets zero feedback |
| CLI + press `s` to stop; OpenCV video window | Not usable for practice at a desk in a browser | Expects a product, gets a lab script |
| gTTS + local Whisper `base` on CPU | Robotic voice, slow transcription, heavy install | Feels cheap vs paid mock-interview tools |
| No job description input | Questions ignore the role you’re applying for | Prep feels generic |
| No adaptive follow-ups | One-shot Q&A, not an interview | Unrealistic |
| No report / rubric | Practice without learning | Wasted time |
| Personal resume PDF committed | Privacy risk | Bad open-source hygiene |
| Unused `transformers` import; Colab leftovers; `Requirements.txt` casing | Fragile onboarding | Contributors bounce |
| README clone command typo (`git https://...`) | First step fails | Trust drop |

## What candidates actually need (jobs-to-be-done)

1. Upload resume + paste JD → get a plan tailored to *that* role.
2. Practice **out loud** with a realistic interviewer voice.
3. Get scored feedback with gaps and better answer framing — not a black box.
4. Bring their own API keys (BYOK) so they don’t buy another $30–50/mo SaaS seat.
5. Swap STT/TTS vendors when one is down, expensive, or weak on their accent.

## What open-source community needs

- Runs with **mock providers** (zero keys) for demos and CI.
- Pluggable **Cartesia / Deepgram / ElevenLabs** for STT and TTS.
- OpenAI-compatible LLM (Groq / OpenAI / Ollama) for questions + scoring.
- Clear MIT license, `.env.example`, no personal data in the repo.
- Browser UI that feels intentional, not a dashboard template.

## Competitive gap we fill

Paid tools (Final Round, Interviewing.io practice, etc.) charge for the loop. Existing OSS often locks you to one realtime stack (LiveKit + one vendor) or ships incomplete. OpenInterview keeps the software free, keys yours, and lets you mix providers.
