# Contributing to OpenInterview

Thanks for helping. The most valuable contributions are **interview packs** (practice content) and
**honest evaluation** (better offline signals, rubric tests). Code changes are welcome too.

## Ground rules

- **Practice, never live assistance.** OpenInterview helps people prepare. We will not merge features that
  feed answers to someone during a real interview (screen overlays, hidden copilots, live answer suggestions).
- **Original content only.** No questions copied from paid platforms, leaked company question banks, or
  "asked at <Company>" claims you can't source publicly. Write your own prompts.
- **No personal data.** No real resumes, names, or transcripts in issues, tests or packs. Use synthetic text.
- **Scores must be honest.** If a change affects scoring, include a test showing it doesn't reward length or
  verbosity, and keep the offline report labelled as signals, not a grade.

## Dev setup

```bash
cd backend && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
PYTHONPATH=. pytest -q                     # tests never touch your data/ folder or real keys

cd ../frontend && npm install
npm run lint && npm run build              # what CI runs
```

## Writing an interview pack

Create `interview-packs/<pack-id>/pack.yaml`. Folder packs are labelled **curated** in the UI; entries in
`catalog.yaml` are **starter** packs built from shared templates, so turning a starter into a folder pack is
a great first PR.

```yaml
id: my-pack                 # folder name, lowercase-hyphenated, unique
version: "1.0.0"
name: My Pack
description: One sentence on who this is for and what it practises.
role: software-engineer     # closest role preset id (see GET /api/roles)
experience: entry-level     # entry-level | entry-to-mid | mid | senior
duration_minutes: 30
rounds: [technical]         # hr | behavioral | technical | resume_defence | system_design | case | screen | code_review
interview:
  type: technical           # ai_screen and code_review skip resume-claim questions
  ai_assistance: prohibited
modes: [learn, drill, mock]
policy:
  max_followups: 2          # 0 = no follow-ups (AI-screen style)
  allow_hints: true         # hints/coaching in Learn mode
  allow_hints_in_mock: false
  time_limit_seconds: 0     # soft per-answer budget; 0 = default for the question kind
warmup:                     # optional opener (first question)
  - kind: warmup
    prompt: Give a two-minute overview of your background.
    competency: communication
    follow_up_hint: Why this role now?
questions:
  - kind: technical         # drives the time budget and which signals are checked
    prompt: What is an index, and when would you avoid adding one?
    competency: databases   # skill-memory bucket; reuse existing names where you can
    follow_up_hint: How do indexes affect writes?   # the offline interviewer's probe
    time_limit_seconds: 0   # optional per-question override
  - kind: code_review
    competency: correctness
    prompt: |
      Review this function. Code goes in a fenced block and is rendered as code.
      ```python
      def dedupe(items):
          return list(set(items))
      ```
    follow_up_hint: What test would have caught it?
closing:                    # optional closer (last question, when 5+ questions)
  - kind: closing
    prompt: What questions do you have for us?
    competency: curiosity
    follow_up_hint: Ask something specific to the team.
license: CC-BY-4.0
```

Checklist for a pack PR:

- [ ] At least 6 questions so a 6-question mock never repeats (the planner tops up from a shared pool, but
      your pack should stand alone).
- [ ] Every question has a `follow_up_hint` that a real interviewer would ask next.
- [ ] `pytest -q` passes (it loads every pack and checks no plan repeats a question).
- [ ] Map it to a role in `backend/app/services/model_catalog.py` (`ROLE_TO_PACK` or `PACK_TO_ROLE`) if it
      should appear for that role.

## Pull requests

Keep PRs focused, describe how you tested, and run the CI commands above locally first.
