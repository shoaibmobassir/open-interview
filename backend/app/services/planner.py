from __future__ import annotations

from app.config import Settings
from app.models import Level, PracticeMode, Question, Track
from app.services import answer_signals
from app.services.orchestrator import OrchestratorPlan, orchestrate_interview
from app.services.packs import get_pack
from app.services.providers.llm_router import LlmProvider


def plan_questions(
    settings: Settings,
    *,
    pack_id: str,
    role: str,
    level: Level,
    track: Track,
    resume_text: str,
    job_description: str,
    count: int,
    mode: PracticeMode,
    llm_provider: LlmProvider,
) -> tuple[list[Question], object, OrchestratorPlan]:
    del track  # pack drives rounds; track kept for API compatibility
    pack = get_pack(pack_id)
    plan = orchestrate_interview(
        settings,
        pack=pack,
        role=role,
        level=level,
        resume_text=resume_text,
        job_description=job_description,
        count=count,
        mode=mode,
        llm_provider=llm_provider,
    )
    for q in plan.questions:
        if not q.time_limit_seconds:
            q.time_limit_seconds = pack.policy.time_limit_seconds or answer_signals.time_budget(q.kind)
    return plan.questions, pack, plan
