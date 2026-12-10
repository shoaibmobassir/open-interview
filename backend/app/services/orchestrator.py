from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.config import Settings
from app.models import Level, PracticeMode, Question
from app.services.packs import PackMeta, PackQuestion, planned_questions
from app.services.providers.llm_router import LlmProvider, LlmRole, chat_json
from app.services import resume_defence


@dataclass
class OrchestratorPlan:
    analysis: str
    rounds: list[str]
    questions: list[Question]
    agent_notes: list[str]


def _pack_to_questions(items: list[PackQuestion], count: int) -> list[Question]:
    out: list[Question] = []
    for item in items[:count]:
        out.append(
            Question(
                id=str(uuid.uuid4()),
                kind=item.kind,
                prompt=item.prompt,
                competency=item.competency,
                follow_up_hint=item.follow_up_hint,
                claim_text="",
                round=getattr(item, "round", "") or item.kind,
            )
        )
    return out


def orchestrate_interview(
    settings: Settings,
    *,
    pack: PackMeta,
    role: str,
    level: Level,
    resume_text: str,
    job_description: str,
    count: int,
    mode: PracticeMode,
    llm_provider: LlmProvider,
) -> OrchestratorPlan:
    """Analyzer → planner → specialized round agents (prompt roles), then merged question list."""

    # Resume-defence packs stay claim-tree first.
    if pack.id == "resume-defence":
        questions = resume_defence.build_resume_defence_questions(
            settings,
            resume_text=resume_text or "Software engineer with project experience.",
            role=role,
            count=count,
            llm_provider=llm_provider,
        )
        for q in questions:
            if not q.round:
                q.round = "resume_defence" if q.kind == "resume_defence" else q.kind
        return OrchestratorPlan(
            analysis="Resume defence pack: claim tree generated from resume.",
            rounds=["resume_defence"],
            questions=questions,
            agent_notes=["resume_defence_agent"],
        )

    seed = planned_questions(pack, max(count, 8))
    rounds = pack.rounds or ["technical", "behavioral"]

    payload = chat_json(
        settings,
        provider=llm_provider,
        role=LlmRole.interviewer,
        temperature=0.35,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are the OpenInterview orchestrator. First analyze the resume and JD, "
                    "then produce a multi-round interview plan. Return ONLY JSON:\n"
                    "{"
                    '"analysis":"short diagnosis of strengths/gaps",'
                    '"rounds":["hr"|"behavioral"|"technical"|"resume_defence"|"system_design"|"case"],'
                    '"agent_notes":["which specialist agents to emphasize"],'
                    '"questions":[{"kind":"","prompt":"","competency":"","follow_up_hint":"","round":""}]'
                    "}\n"
                    f"Produce exactly {count} questions. Mix rounds based on pack requirements. "
                    "Prefer resume-specific probes. Do not invent employers or metrics. "
                    f"Mode={mode.value}. Level={level.value}. Pack={pack.id}."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Role: {role}\nDesired rounds: {rounds}\nTopics: {pack.topics}\n"
                    f"Seed bank: {[q.prompt for q in seed[:12]]}\n"
                    f"Resume:\n{resume_text[:7000] or '(none)'}\n\n"
                    f"Job description:\n{job_description[:4000] or '(none)'}"
                ),
            },
        ],
    )

    if payload and isinstance(payload.get("questions"), list):
        questions: list[Question] = []
        for item in payload["questions"]:
            prompt = str(item.get("prompt") or "").strip()
            if not prompt:
                continue
            questions.append(
                Question(
                    id=str(uuid.uuid4()),
                    kind=str(item.get("kind") or "technical"),
                    prompt=prompt,
                    competency=str(item.get("competency") or "general"),
                    follow_up_hint=str(item.get("follow_up_hint") or ""),
                    round=str(item.get("round") or item.get("kind") or "technical"),
                )
            )
        if len(questions) >= 3:
            return OrchestratorPlan(
                analysis=str(payload.get("analysis") or "Orchestrator plan ready."),
                rounds=[str(r) for r in (payload.get("rounds") or rounds)],
                questions=questions[:count],
                agent_notes=[str(a) for a in (payload.get("agent_notes") or [])],
            )

    # Deterministic multi-round assembly without LLM
    assembled: list[Question] = []
    for round_name in rounds:
        round_qs = [q for q in seed if (q.round or q.kind) == round_name or q.round == round_name]
        if not round_qs:
            round_qs = [q for q in seed if q.kind == round_name]
        for q in round_qs[: max(1, count // max(len(rounds), 1))]:
            assembled.append(
                Question(
                    id=str(uuid.uuid4()),
                    kind=q.kind,
                    prompt=q.prompt.replace("this role", role),
                    competency=q.competency,
                    follow_up_hint=q.follow_up_hint,
                    round=round_name,
                )
            )

    # If resume present, inject one defence question
    if resume_text and not any(q.round == "resume_defence" for q in assembled):
        claims = resume_defence.extract_claims_heuristic(resume_text)
        if claims:
            claim = claims[0]
            assembled.insert(
                1,
                Question(
                    id=str(uuid.uuid4()),
                    kind="resume_defence",
                    prompt=f'You wrote: "{claim.text}" — defend the ownership, metric, and main trade-off.',
                    competency="ownership",
                    follow_up_hint="What failed, and what did you learn?",
                    claim_text=claim.text,
                    round="resume_defence",
                ),
            )

    if len(assembled) < count:
        assembled.extend(_pack_to_questions(seed, count - len(assembled)))

    # Ensure HR opener for campus/hr packs
    if "hr" in rounds and assembled and assembled[0].round != "hr":
        assembled.insert(
            0,
            Question(
                id=str(uuid.uuid4()),
                kind="hr",
                prompt=f"Tell me about yourself and why you want the {role} role.",
                competency="communication",
                follow_up_hint="What are you optimizing for in your next role?",
                round="hr",
            ),
        )

    return OrchestratorPlan(
        analysis=(
            "Heuristic orchestrator (no LLM key): built a multi-round plan from pack rounds + resume claims."
        ),
        rounds=rounds,
        questions=assembled[:count],
        agent_notes=[f"{r}_agent" for r in rounds],
    )
