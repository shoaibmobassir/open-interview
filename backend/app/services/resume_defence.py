from __future__ import annotations

import re
import uuid
from dataclasses import dataclass

from app.config import Settings
from app.models import Question
from app.services.providers.llm_router import LlmProvider, LlmRole, chat_json


CLAIM_PATTERNS = [
    re.compile(r"(?i)\b(\d+\s*%|\d+\s*x|recall@\d+|precision@\d+|latency|throughput|users?|requests?/s)\b"),
    re.compile(r"(?i)\b(built|developed|designed|implemented|led|owned|migrated|optimized|reduced|improved)\b"),
]


@dataclass
class ResumeClaim:
    text: str
    kind: str  # project | metric | skill | ownership


def extract_claims_heuristic(resume_text: str) -> list[ResumeClaim]:
    claims: list[ResumeClaim] = []
    seen: set[str] = set()
    for raw in re.split(r"[\n•\-]+", resume_text):
        line = " ".join(raw.split()).strip(" •-\t")
        if len(line) < 24 or line.lower() in seen:
            continue
        kind = "project"
        if CLAIM_PATTERNS[0].search(line):
            kind = "metric"
        elif re.search(r"(?i)\b(python|java|react|sql|aws|docker|kubernetes|fastapi)\b", line):
            kind = "skill"
        elif re.search(r"(?i)\b(led|owned|managed)\b", line):
            kind = "ownership"
        elif not CLAIM_PATTERNS[1].search(line):
            continue
        seen.add(line.lower())
        claims.append(ResumeClaim(text=line[:240], kind=kind))
        if len(claims) >= 8:
            break
    return claims


def _questions_for_claim(claim: ResumeClaim) -> list[Question]:
    templates = {
        "metric": [
            ("Why did you choose that metric instead of an alternative?", "evaluation"),
            ("What baseline did you compare against, and by how much did you improve?", "measurement"),
            ("What would break that metric if traffic or data grew 10x?", "scale"),
        ],
        "project": [
            ("Which parts did you personally implement versus inherit?", "ownership"),
            ("What was the most significant failure or dead-end in that work?", "failure"),
            ("What trade-off would you reverse today?", "judgment"),
        ],
        "ownership": [
            ("How did you make decisions when stakeholders disagreed?", "leadership"),
            ("What did you own end-to-end, including production consequences?", "ownership"),
        ],
        "skill": [
            ("Give a concrete example from your resume where you applied this under constraints.", "application"),
            ("What did you get wrong the first time you used this skill in production?", "depth"),
        ],
    }
    picks = templates.get(claim.kind, templates["project"])
    out: list[Question] = []
    for prompt_tail, competency in picks[:2]:
        out.append(
            Question(
                id=str(uuid.uuid4()),
                kind="resume_defence",
                prompt=f'You wrote: "{claim.text}" — {prompt_tail}',
                competency=competency,
                follow_up_hint="Be specific: numbers, decisions, and your personal contribution.",
                claim_text=claim.text,
            )
        )
    return out


def build_resume_defence_questions(
    settings: Settings,
    *,
    resume_text: str,
    role: str,
    count: int,
    llm_provider: LlmProvider,
) -> list[Question]:
    payload = chat_json(
        settings,
        provider=llm_provider,
        role=LlmRole.interviewer,
        messages=[
            {
                "role": "system",
                "content": (
                    "Extract interviewable resume claims. Return ONLY JSON "
                    '{"claims":[{"text":"...","kind":"project|metric|skill|ownership"}]} '
                    "Max 8 claims. Do not invent facts."
                ),
            },
            {
                "role": "user",
                "content": f"Role: {role}\n\nResume:\n{resume_text[:7000]}",
            },
        ],
    )
    claims: list[ResumeClaim] = []
    if payload and isinstance(payload.get("claims"), list):
        for item in payload["claims"]:
            text = str(item.get("text") or "").strip()
            kind = str(item.get("kind") or "project")
            if text:
                claims.append(ResumeClaim(text=text[:240], kind=kind))
    if not claims:
        claims = extract_claims_heuristic(resume_text)

    questions: list[Question] = [
        Question(
            id=str(uuid.uuid4()),
            kind="warmup",
            prompt="Give a two-minute overview of your background and the work you want to be known for.",
            competency="communication",
            follow_up_hint="Which project best represents your judgment under uncertainty?",
        )
    ]
    for claim in claims:
        questions.extend(_questions_for_claim(claim))
        if len(questions) >= count:
            break

    generic = [
        ("Pick the hardest technical decision on your resume and defend it.", "judgment",
         "What alternatives did you reject and why?"),
        ("Which line on your resume would you least like to be questioned on, and why?", "self-awareness",
         "Defend it now as if the interviewer doubted it."),
        ("Choose one project and explain it end to end: problem, your part, result, and what broke.", "ownership",
         "Which parts did you personally implement?"),
        ("What number on your resume are you most proud of? How was it measured, and against what baseline?",
         "measurement", "Could the improvement have come from something else?"),
        ("Tell me about a resume project that failed or was abandoned. What did you learn?", "failure",
         "What would you do differently today?"),
        ("If I called your teammate on that project, what would they say you did?", "collaboration",
         "Where would their account differ from yours?"),
    ]
    for prompt, competency, hint in generic:
        if len(questions) >= count:
            break
        questions.append(
            Question(
                id=str(uuid.uuid4()),
                kind="resume_defence",
                prompt=prompt,
                competency=competency,
                follow_up_hint=hint,
            )
        )

    questions = questions[:count]
    questions[-1] = Question(
        id=str(uuid.uuid4()),
        kind="closing",
        prompt="What would you want a hiring manager to remember about your strongest project?",
        competency="narrative",
        follow_up_hint="What evidence would convince a skeptical interviewer?",
    )
    return questions
