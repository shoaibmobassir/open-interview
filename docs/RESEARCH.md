# Research: how interviews changed, what candidates struggle with, and what an open AI interview system should be

*December 2026. Sources are listed at the end. Many hiring statistics come from vendors or blogs rather than
peer-reviewed studies; treat single numbers as indicative and look at the direction, which the sources agree on.*

## TL;DR

1. **The interview has split in two.** Remote first rounds are now often run by AI: one-way video or a
   conversational AI interviewer, scored from the transcript against a rubric. Final rounds are moving back
   **in person** because AI copilots made remote answers hard to trust.
2. **Interviewers test understanding, not recall.** There are more follow-ups and "explain your own work"
   probes, and some companies now run coding rounds where you **review and fix code an AI wrote**.
3. **Candidates' core problems haven't changed, but they hurt more now:** they know the material but can't
   say it under time pressure, they can't defend their own resume, and they get **no feedback** after
   rejections. Add anxiety about AI screens they've never practised for.
4. **So an open AI interview system should be a gym, not a copilot.** It should rehearse both halves (timed AI
   screens and probing human-style rounds), give honest feedback grounded in the candidate's own words, and
   turn each weakness into a short drill. It should run fully offline or with the user's own keys, and refuse
   to become a live-interview cheating tool.

## 1. How the interview pattern changed (2024 → 2026)

| Shift | What's happening | Confidence |
|---|---|---|
| **AI runs the first round** | HireVue (one-way recorded video, about 5–8 questions), and Mercor and micro1 (conversational AI, about 20–40 min) run first-round screens. Scoring is mostly the transcript against a rubric; HireVue dropped facial analysis. On some platforms the AI interview is the only screen, with limited retakes. | Medium: multiple guides agree, few primary sources |
| **AI screens feel unforgiving** | Candidates report the AI cutting them off or moving on mid-thought, especially in a second language. One analysis cites 38% of candidates abandoning a process because of an AI interview (unverified). | Low–medium |
| **AI is widespread in campus hiring** | Deloitte India Campus Workforce Trends 2026: 86% of organisations say AI is transforming recruitment. 72% use it for resume screening and 48% for AI-based assessments. | High (primary press release) |
| **Cheating pushed finals back in person** | A detection vendor flagged 38.5% of 19,368 AI-run interviews, rising to 48% for software engineering. That is a model threshold, not proven misconduct. Google, McKinsey and Cisco reportedly added in-person rounds. The common pattern is a remote front half and an in-person back half. | Medium (vendor data; company claims secondhand) |
| **More follow-ups to test real understanding** | Companies that stay remote add proctoring and **more follow-up questions** to check that candidates understand their own answers. | Medium |
| **AI-assisted coding rounds** | Canva replaced a CS-fundamentals screen with an AI-assisted round graded on finding and fixing issues in AI-generated code. Meta trialled an AI-enabled round. Google reportedly allows an approved assistant in a code-comprehension round from H2 2026. Amazon reportedly stays no-AI. | Medium (Canva self-published; others secondhand) |
| **Skills and proof of work over degrees** | TeamLease EdTech (H1 2026) says fresher employability is increasingly tied to internships, projects, portfolios and hackathons. NACE reports skills-based hiring rising. | Medium–high |
| **Uneven campus market** | India Skills Report 2026: employability is 56.35%, up from 54.81%. Unstop: 84% of undergraduates are unplaced. Some private colleges report steep placement drops. | Medium (different samples disagree) |

**What this means for a candidate in 2026:** expect a timed, rubric-scored AI screen first, then humans who will
dig into your resume and ask "why?" until you run out of depth, possibly with an AI-written snippet to critique.

## 2. What students and early-career candidates struggle with

| # | Problem | Evidence |
|---|---|---|
| P1 | **Knowing it but not being able to say it.** They solve problems alone, then freeze, ramble or lose structure out loud. | Repeated across prep communities. This is the founding premise of the project (`docs/PRODUCT.md`). |
| P2 | **Can't defend their own resume.** Metrics they can't explain, unclear "we vs I", no failure story. Proof-of-work hiring makes this the main event. | Skills-based hiring trend. Interviewers adding follow-ups to test understanding. |
| P3 | **No feedback loop.** Rejections arrive silently, so preparation never targets the real gap. | 40% in a 2026 NZ survey got little or no feedback. Greenhouse: about 70% of candidates want feedback, and roughly 53–75% have been ghosted. |
| P4 | **Unprepared for AI screens.** Timed answers, no follow-ups to recover, uncertainty about what is scored, worse for non-native speakers. | AI-screen guides and candidate reports. 89% of 2026 grads fear AI taking entry-level jobs (Monster). |
| P5 | **Unprepared for AI-assisted rounds.** They practise writing code from scratch but not reviewing, verifying or explaining AI-written code. | Canva, Meta and Google formats. |
| P6 | **Cost and access.** Mock-interview SaaS and coaching cost money many students don't have. Mentors are scarce outside top campuses. | Market pricing. Placement outcomes uneven across colleges. |
| P7 | **Anxiety.** Low-stakes repetition helps; one survey found about 48% of students felt AI interviews were less intimidating than human ones. | Japanese student survey (May 2026). Monster 2026. |
| P8 | **Fake confidence from bad tools.** Chatbots that give a high score for a long answer teach rambling. LLM judges have documented verbosity, position and self-preference biases. | LLM-as-judge literature (2023–2026). |

## 3. Problem → what the system should do

| Problem | Product response | Status in this repo |
|---|---|---|
| P1 say it out loud | Voice-first room. **Visible per-answer time budget** by question type. Headline-first drills for long answers. Words-per-minute when voice is used. | ✅ timer and budgets, length-band feedback, "60-second version" drill |
| P2 resume defence | Claim extraction becomes a question tree (ownership, metric baseline, failure, scale). Offline interviewer probes **"we → I"**, **"what was the result?"** and **"why that approach?"** | ✅ resume-defence pack, signal-driven follow-ups |
| P3 no feedback | Evidence-grounded report: **verbatim quotes** (checked against the transcript), what was missing, one drill per weakness, skill memory with spaced re-practice, history to compare runs. | ✅ quote verification, drills, history page |
| P4 AI screens | **AI First-Round Screen pack**: 90-second answers, no follow-ups, rubric on relevance, structure, specificity and concision. | ✅ `interview-packs/ai-screen` |
| P5 AI-assisted rounds | **AI-Assisted Coding Review pack**: AI-written snippets with subtle bugs to explain, fix and test. | ✅ `interview-packs/ai-assisted-coding` |
| P6 cost | MIT, runs with zero keys (offline mode) or Ollama locally. BYOK for cloud models and voice. | ✅ existing |
| P7 anxiety | Learn → Drill → Mock progression. Learn mode coaches structure; Mock never hints. | ✅ existing |
| P8 honest scores | Offline report is **"signals, not a grade"** and doesn't reward length. LLM evaluator prompted with anchors, told not to reward verbosity, told to treat answers as data. Scores are clamped and parsed safely. | ✅ this pass. 🔜 calibration set (below) |

## 4. How an open-source AI interview system should be built

```
            ┌──────────────┐   packs (YAML, community)     ┌────────────────────┐
 resume ──► │   Planner    │◄──────────────────────────────│ Interview Packs    │
 JD     ──► │ (LLM or      │   rounds, topics, budgets     │ curated / starter  │
            │  offline)    │                               └────────────────────┘
            └──────┬───────┘
                   │ questions + time budgets
            ┌──────▼───────┐  answer + seconds   ┌──────────────────────┐
 voice/text │ Interviewer  │────────────────────►│ Answer signals        │ (shared, deterministic)
 ─────────► │ policy       │◄────────────────────│ result · reasoning ·  │
            │ probe/clarify│  next move          │ ownership · length ·  │
            │ /advance     │                     │ hedging · wpm         │
            └──────┬───────┘                     └──────────┬───────────┘
                   │ transcript (exchanges)                  │
            ┌──────▼───────┐  LLM judge (optional), verified quotes, clamped scores
            │  Evaluator   │──────────────────────────────────────────────►  Report
            └──────┬───────┘
                   │ competencies, drills
            ┌──────▼───────┐
            │ Skill memory │  SQLite, spaced re-test, history
            └──────────────┘
```

Principles:

1. **Interviewer and evaluator are separate.** The interviewer decides the next move live; the evaluator judges
   the whole transcript afterwards with a different prompt (optionally a different model). Mixing them makes
   the interviewer grade-chase.
2. **Deterministic signals underneath the LLM.** The same signal module drives offline follow-ups, offline
   scoring and sanity checks on LLM output (quote verification, fallback evidence for turns the model
   skipped). The product works without keys and degrades honestly.
3. **Evidence or it didn't happen.** Every judgement points at a verbatim quote. Quotes the model invents are
   replaced with real ones.
4. **Practice the format you'll face.** Packs encode format (timed screen, probing human, code review), not
   just topic. Time budgets and follow-up limits are pack policy.
5. **Local-first and BYOK.** No account and no telemetry. Keys stay in memory for the session and are never
   written to disk. Sessions and skills live in local SQLite. The API binds to localhost by default.
6. **Integrity by design.** It's a gym, not a copilot. No overlay, no live-answer mode, nothing that runs
   during a real interview. This is a stated contribution rule.
7. **Measure the judge.** Ship an evaluation set with answers and human labels, so changes to prompts and
   models can be checked for length bias and agreement before merging.

## 5. Roadmap

**Done in this pass:** session persistence; idempotent scoring (no double-counted skills); verified quotes;
safe score parsing; signal-based offline interviewer and evaluator; follow-up/answer pairing; time budgets and
timer; Safari recording; AI-screen and AI-assisted coding packs; no repeated questions; starter/curated
labels; LLM timeouts; localhost binding and a client base-URL guard; CI; contributing guide.

**Next (high value, modest effort):**
- **Calibration set (`evals/`)**: about 50 synthetic answers per question kind with human labels. CI checks
  that the offline scorer and a reference LLM judge don't prefer padded answers and agree with the labels
  within a set tolerance.
- **Barge-in for AI-screen realism**: optionally cut the answer off at the budget, as real screens do.
- **Delivery metrics from audio**: pace, long pauses and filler rate from STT word timestamps (Deepgram and
  ElevenLabs return them).
- **Spaced re-test**: when a skill's `next_review` is due, start a 3-question drill session on that
  competency with *new* prompts.
- **Turn more starter packs into curated folder packs** (good first issues).

**Later:** realtime voice (WebRTC, for example LiveKit or Pipecat) with natural turn-taking; a code editor for
code-review rounds; multilingual practice; an optional peer-review mode where two students swap transcripts.

## Sources

- Fabric hiring-fraud data via The Interview Guys: https://blog.theinterviewguys.com/the-state-of-hiring-fraud-2026-when-38-5-of-candidates-are-cheating/
- Onsite interviews returning: https://www.techinterview.org/post/3233477250/onsite-interviews-back-2026-remote-screening-broke/ · https://joinroundzero.com/blog/in-person-interviews-are-back · https://www.refolk.ai/blog/in-person-interview-mandate-2026-commute-radius-sourcing
- Trust crisis in remote coding answers: https://www.mockexperts.com/blog/us-tech-interviews-ai-cheating-leetcode-trust-crisis-2026 · https://easontechtalk.com/tech-interviews-ai-era/
- AI interviewers (HireVue, Mercor, micro1): https://solvro.in/solutions/how-to-pass-an-ai-interview · https://workinsiders.com/what-is-an-ai-interview/ · https://interviewcopilot.co/blog/ai-interviewer-screen-senior-engineers-2026 · https://en.wikipedia.org/wiki/HireVue
- AI in coding interviews: https://www.techradar.com/pro/meta-is-going-to-let-candidates-use-ai-in-job-interviews · https://careers.northeastern.edu/blog/2026/05/13/googles-ai-assisted-coding-interview-2026-guide/ · https://www.techinterview.org/post/3233474911/ai-tool-policy-tracker-tech-companies-2026/
- Deloitte India Campus Workforce Trends 2026: https://deloitte.com/in/en/about/press-room/india-s-campus-talent-landscape-pivots-to-skill-based-hiring-as-86-percent-of-employers-adopt-ai-in-recruitment--deloitte-india.html
- TeamLease EdTech fresher report: https://news.careers360.com/ai-data-digital-skills-fresher-hiring-degree-screening-proof-of-work-adaptability-teamlease-edtech-report-india
- Placement data: https://www.outlookbusiness.com/corporate/jobs-are-there-but-most-students-arent-getting-them-heres-why · https://www.thequint.com/jobs/campus-placement-jobs-fall-economic-crisis-unemployment-iit-iim-ai-degrees · https://trak.in/stories/campus-placements-down-by-20-as-ai-takes-over-entry-level-jobs/
- Graduate AI anxiety (Monster 2026): https://www.monster.com/career-advice/research/graduate-ai-readiness
- Student views on AI interviews (Japan): https://note.com/noble_fish3562/n/n43fc058a6665?hl=en
- Feedback and ghosting: https://www.staffingindustry.com/news/global-daily-news/nearly-half-of-new-zealand-job-seekers-have-been-ghosted-by-employers · https://www.pin.com/blog/candidate-ghosting/ · https://www.livecareer.com/resources/careers/ghosting-consequences
- LLM-as-judge bias: https://arxiv.org/html/2606.19544 · https://arxiv.org/pdf/2606.13685 · https://arxiv.org/pdf/2411.15594 · https://arxiv.org/pdf/2412.05579
- Hiring-AI regulation (context for anyone deploying this for employers, which OpenInterview is not): https://www.morganlewis.com/ru/pubs/2026/06/changes-to-eu-ai-act-deadlines-what-it-means-for-employers-and-hr-technology-providers · https://resources.rework.com/libraries/ai-for-hr/ai-hiring-laws
- Open-source peers: https://github.com/GrillKit/grillkit · https://github.com/sh78ba/Interviewa · https://www.producthunt.com/p/aural-2/aural-4
