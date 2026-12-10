# OpenInterview product decisions

## Research verdict

Students and early-career professionals often fail interviews for reasons that LeetCode volume does not fix:

1. They know the answer but cannot narrate it under pressure.
2. They cannot defend resume claims (metrics, ownership, failure modes).
3. Rejections arrive without actionable feedback, so preparation stays unstructured.

Market context (2025–2026 surveys, different populations — not one dataset): Mercer | Mettl Graduate Skill Index 2025 (~42.6% employability under their methodology); NACE Job Outlook 2026 (~70% skills-based hiring); Deloitte India Campus Workforce Trends 2026 (~86% AI transforming recruitment). Candidates must prepare for both traditional and AI-enabled screens.

Open-source peers (DeepInterview, GrillKit, Euron, Local AI Interviewer) already offer voice mocks. Differentiation is the **improvement loop**: diagnose → prescribe drills → skill memory → re-test.

## Principle

Optimize for **candidate improvement**, not vanity scores.

## MVP scope (this release)

- Resume defence engine
- Adaptive interviewer policy (probe / clarify / hint / escalate / advance / coach)
- Evidence-grounded evaluation with quotes + drills
- Skill memory (local SQLite)
- Learn / Drill / Mock modes
- Interview Packs (YAML)
- LiteLLM providers: mock, DeepSeek, OpenRouter, Groq, OpenAI, Ollama
- Voice: Cartesia, Deepgram, ElevenLabs, mock

Deferred: coding IDE, whiteboard, LiveKit rewrite, InterviewBench, Next.js migration.

## How candidates should prepare (product teaching)

1. Speak before you type.
2. Defend every resume claim.
3. Practice follow-ups deliberately.
4. Review evidence quotes, not vibes.
5. Spaced re-test on the same competency with a new prompt.
