from __future__ import annotations

from app.config import Settings
from app.models import (
    Drill,
    EvidenceItem,
    Report,
    ScoreDimension,
    Turn,
    TurnEvidence,
)
from app.services.providers.llm_router import LlmProvider, LlmRole, chat_json


def _quote(answer: str, max_len: int = 140) -> str:
    text = " ".join(answer.split())
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def _heuristic_turn(turn: Turn) -> TurnEvidence:
    words = len(turn.answer.split())
    technical = 55 if words < 40 else 72 if words < 100 else 80
    communication = 50 if words < 40 else 68 if words < 120 else 78
    if turn.follow_ups:
        technical = max(40, technical - 8)
    quote = _quote(turn.answer) if turn.answer else "(no answer captured)"
    demonstrated = []
    missing = []
    if words >= 40:
        demonstrated.append("Provided a multi-sentence response with some concrete detail.")
    else:
        missing.append("Answer lacked concrete examples or measurable outcomes.")
    if any(k in turn.answer.lower() for k in ("because", "trade", "measured", "we", "i ")):
        demonstrated.append("Attempted to justify a decision or ownership.")
    else:
        missing.append("Did not clearly justify decisions or personal ownership.")
    if turn.follow_ups and words < 80:
        missing.append("Follow-up answers stayed shallow relative to the probe.")

    drill = Drill(
        id=f"drill-{turn.question_id[:8]}",
        competency=turn.competency or "communication",
        prompt=(
            f"Re-answer aloud in 90 seconds using Clarify → Approach → Evidence → Trade-off: {turn.question}"
        ),
        why="Targeted re-practice for a shallow or unstructured turn.",
    )
    return TurnEvidence(
        question_id=turn.question_id,
        question=turn.question,
        competency=turn.competency or "general",
        technical_score=technical,
        communication_score=communication,
        items=[
            EvidenceItem(
                demonstrated=demonstrated or ["Showed up and completed the turn."],
                missing=missing or ["Could deepen trade-offs and validation."],
                quote=quote,
                recommended_drill=drill,
            )
        ],
    )


def evaluate_session(
    settings: Settings,
    *,
    role: str,
    turns: list[Turn],
    resume_text: str,
    job_description: str,
    llm_provider: LlmProvider,
    pack_id: str,
) -> Report:
    turn_evidence = [_heuristic_turn(t) for t in turns]

    payload = chat_json(
        settings,
        provider=llm_provider,
        role=LlmRole.evaluator,
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an independent interview evaluator. Separate technical correctness from "
                    "communication. Every important judgment must quote the candidate. Return ONLY JSON: "
                    "{"
                    '"overall":0-100,'
                    '"summary":"...",'
                    '"dimensions":[{"name":"","score":0,"note":""}],'
                    '"strengths":[""],'
                    '"gaps":[""],'
                    '"next_steps":[""],'
                    '"turns":[{'
                    '"question_id":"","technical_score":0,"communication_score":0,'
                    '"demonstrated":[""],"missing":[""],"quote":"","drill_prompt":"","drill_competency":""'
                    "}]"
                    "}"
                ),
            },
            {
                "role": "user",
                "content": str(
                    {
                        "role": role,
                        "pack_id": pack_id,
                        "job_description": job_description[:3000],
                        "resume": resume_text[:3000],
                        "turns": [
                            {
                                "question_id": t.question_id,
                                "question": t.question,
                                "answer": t.answer,
                                "follow_ups": t.follow_ups,
                                "competency": t.competency,
                            }
                            for t in turns
                        ],
                    }
                ),
            },
        ],
    )

    if payload:
        by_id = {t.question_id: t for t in turns}
        rebuilt: list[TurnEvidence] = []
        for item in payload.get("turns") or []:
            qid = str(item.get("question_id") or "")
            turn = by_id.get(qid)
            if not turn:
                continue
            drill = Drill(
                id=f"drill-{qid[:8]}",
                competency=str(item.get("drill_competency") or turn.competency or "general"),
                prompt=str(
                    item.get("drill_prompt")
                    or f"Re-practice with evidence: {turn.question}"
                ),
                why="Prescribed from evidence-grounded evaluation.",
            )
            rebuilt.append(
                TurnEvidence(
                    question_id=qid,
                    question=turn.question,
                    competency=turn.competency or "general",
                    technical_score=int(item.get("technical_score") or 60),
                    communication_score=int(item.get("communication_score") or 60),
                    items=[
                        EvidenceItem(
                            demonstrated=[str(x) for x in (item.get("demonstrated") or [])],
                            missing=[str(x) for x in (item.get("missing") or [])],
                            quote=str(item.get("quote") or _quote(turn.answer)),
                            recommended_drill=drill,
                        )
                    ],
                )
            )
        if rebuilt:
            turn_evidence = rebuilt

        dimensions = [
            ScoreDimension(
                name=str(d.get("name") or "general"),
                score=int(d.get("score") or 0),
                note=str(d.get("note") or ""),
            )
            for d in (payload.get("dimensions") or [])
        ]
        drills = [ev.items[0].recommended_drill for ev in turn_evidence if ev.items]
        # Deduplicate by competency, keep top 3
        seen: set[str] = set()
        unique_drills: list[Drill] = []
        for drill in drills:
            if drill.competency in seen:
                continue
            seen.add(drill.competency)
            unique_drills.append(drill)
            if len(unique_drills) >= 3:
                break

        tech_avg = int(sum(e.technical_score for e in turn_evidence) / max(len(turn_evidence), 1))
        comm_avg = int(sum(e.communication_score for e in turn_evidence) / max(len(turn_evidence), 1))
        if not dimensions:
            dimensions = [
                ScoreDimension(name="Technical correctness", score=tech_avg, note="From per-turn evidence."),
                ScoreDimension(name="Communication", score=comm_avg, note="From per-turn evidence."),
                ScoreDimension(
                    name="Handling follow-ups",
                    score=max(40, tech_avg - 10),
                    note="Based on follow-up depth.",
                ),
            ]
        else:
            for dim in dimensions:
                dim.name = dim.name.replace("_", " ").strip().title()

        return Report(
            overall=int(payload.get("overall") or ((tech_avg + comm_avg) // 2)),
            summary=str(payload.get("summary") or "Evidence-grounded evaluation complete."),
            dimensions=dimensions,
            strengths=[str(s) for s in (payload.get("strengths") or [])],
            gaps=[str(g) for g in (payload.get("gaps") or [])],
            next_steps=[str(s) for s in (payload.get("next_steps") or [])],
            model_answers=[],
            turn_evidence=turn_evidence,
            drills=unique_drills,
        )

    # Mock / fallback path
    tech_avg = int(sum(e.technical_score for e in turn_evidence) / max(len(turn_evidence), 1))
    comm_avg = int(sum(e.communication_score for e in turn_evidence) / max(len(turn_evidence), 1))
    drills = [ev.items[0].recommended_drill for ev in turn_evidence if ev.items][:3]
    return Report(
        overall=(tech_avg + comm_avg) // 2,
        summary=(
            "Evidence-based heuristic evaluation (no evaluator LLM key). "
            "Quotes and drills still reference what you said."
        ),
        dimensions=[
            ScoreDimension(name="Technical correctness", score=tech_avg, note="Heuristic length/structure."),
            ScoreDimension(name="Communication", score=comm_avg, note="Heuristic clarity signals."),
            ScoreDimension(
                name="Handling follow-ups",
                score=max(40, tech_avg - 12),
                note="Follow-up pressure handling.",
            ),
        ],
        strengths=["Completed a spoken practice loop.", "Transcript is available for deliberate review."],
        gaps=["Connect answers to measurable evidence.", "Practice answering follow-ups without collapsing structure."],
        next_steps=["Complete the three prescribed drills.", "Re-run a Mock on the same pack in 2–3 days."],
        model_answers=[],
        turn_evidence=turn_evidence,
        drills=drills,
    )
