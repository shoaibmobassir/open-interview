from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.config import Settings
from app.models import PracticeMode, Question
from app.services.packs import PackPolicy
from app.services.providers.llm_router import LlmProvider, LlmRole, chat_json


class InterviewerIntent(str, Enum):
    probe = "probe"
    clarify = "clarify"
    hint = "hint"
    escalate = "escalate"
    advance = "advance"
    coach = "coach"


@dataclass
class PolicyDecision:
    intent: InterviewerIntent
    follow_up: str | None
    reason: str


def _heuristic(question: Question, answer: str, followup_count: int, policy: PackPolicy, mode: PracticeMode) -> PolicyDecision:
    words = len(answer.split())
    allow_hints = policy.allow_hints and (mode != PracticeMode.mock or policy.allow_hints_in_mock)

    if followup_count >= policy.max_followups:
        return PolicyDecision(InterviewerIntent.advance, None, "Max follow-ups reached")

    if words < 25:
        return PolicyDecision(
            InterviewerIntent.clarify,
            "Can you go deeper with a concrete example from your experience?",
            "Answer too short",
        )

    substance = any(
        token in answer.lower()
        for token in ("because", "trade-off", "tradeoff", "measured", "example", "explain", "would", "avoid")
    )
    if words < 55 and not substance and question.follow_up_hint:
        return PolicyDecision(
            InterviewerIntent.probe,
            question.follow_up_hint,
            "Shallow answer — probing planned hint",
        )

    vague = any(token in answer.lower() for token in ("basically", "just use", "i think", "probably", "somehow"))
    if vague and not substance and followup_count < policy.max_followups:
        return PolicyDecision(
            InterviewerIntent.escalate,
            "You used a vague claim — what specifically made that the right choice, and what evidence supported it?",
            "Vague language detected",
        )

    if mode == PracticeMode.learn and allow_hints and words < 50 and not substance:
        return PolicyDecision(
            InterviewerIntent.coach,
            "Structure this as Clarify → Approach → Evidence → Trade-off. Try one more pass with that frame.",
            "Learn mode coaching",
        )

    return PolicyDecision(InterviewerIntent.advance, None, "Sufficient depth for now")


def decide_follow_up(
    settings: Settings,
    *,
    question: Question,
    answer: str,
    followup_count: int,
    policy: PackPolicy,
    mode: PracticeMode,
    llm_provider: LlmProvider,
    resume_text: str = "",
) -> PolicyDecision:
    heuristic = _heuristic(question, answer, followup_count, policy, mode)
    if llm_provider == LlmProvider.mock:
        return heuristic

    allow_hints = policy.allow_hints and (mode != PracticeMode.mock or policy.allow_hints_in_mock)
    payload = chat_json(
        settings,
        provider=llm_provider,
        role=LlmRole.interviewer,
        temperature=0.3,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an interview policy engine. Decide the next interviewer move. "
                    "Return ONLY JSON: "
                    '{"intent":"probe|clarify|hint|escalate|advance|coach","follow_up":string|null,"reason":string}. '
                    "Follow-ups must cite something specific from the candidate answer. "
                    f"max_followups={policy.max_followups}, followup_count={followup_count}, "
                    f"allow_hints={allow_hints}, mode={mode.value}. "
                    "In mock mode never coach or hint. Keep follow_up under 30 words."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Question: {question.prompt}\n"
                    f"Hint bank: {question.follow_up_hint}\n"
                    f"Answer: {answer}\n"
                    f"Resume excerpt: {resume_text[:1500]}"
                ),
            },
        ],
    )
    if not payload:
        return heuristic

    intent_raw = str(payload.get("intent") or heuristic.intent.value)
    try:
        intent = InterviewerIntent(intent_raw)
    except ValueError:
        intent = heuristic.intent

    if mode == PracticeMode.mock and intent in (InterviewerIntent.hint, InterviewerIntent.coach):
        intent = InterviewerIntent.probe if payload.get("follow_up") else InterviewerIntent.advance

    if followup_count >= policy.max_followups:
        return PolicyDecision(InterviewerIntent.advance, None, "Max follow-ups reached")

    follow = payload.get("follow_up")
    follow_up = str(follow).strip() if follow else None
    if intent == InterviewerIntent.advance:
        follow_up = None
    return PolicyDecision(intent=intent, follow_up=follow_up, reason=str(payload.get("reason") or ""))
