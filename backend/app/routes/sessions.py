from __future__ import annotations

import threading

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import Response

from app.config import get_settings
from app.models import (
    AnswerRequest,
    AnswerResponse,
    CompleteDrillRequest,
    CreateSessionRequest,
    JdInsightsRequest,
    ProviderCredentialsModel,
    ProviderStatus,
    Question,
    Exchange,
    Report,
    SessionPublic,
    SessionSummary,
    SpeakRequest,
    Turn,
    VerifyProvidersRequest,
)
from app.services import evaluation, skill_memory
from app.services.credentials import ProviderCredentials
from app.services.interview_policy import InterviewerIntent, decide_follow_up
from app.services.jd_insights import analyze_job_description
from app.services.model_catalog import (
    LLM_MODEL_CATALOG,
    PACK_TO_ROLE,
    ROLE_TO_PACK,
    live_openrouter_models,
    packs_for_role,
)
from app.services.packs import ROLE_PRESETS, list_packs
from app.services.parsers.resume import available_parsers, parse_resume
from app.services.planner import plan_questions
from app.services.provider_verify import verify_llm, verify_voice_key
from app.services.providers.llm_router import LlmProvider, available_llm
from app.services.store import Session, store
from app.services.stt import available_stt, transcribe
from app.services.tts import available_tts, speak

router = APIRouter(prefix="/api")


def _creds_from_model(model: ProviderCredentialsModel) -> ProviderCredentials:
    return ProviderCredentials(**model.model_dump())


def _session_settings(session: Session):
    base = get_settings()
    if session.runtime_settings is not None:
        return session.runtime_settings
    return base


def _public(session: Session) -> SessionPublic:
    return SessionPublic(
        id=session.id,
        role=session.role,
        level=session.level,
        track=session.track,
        pack_id=session.pack_id,
        mode=session.mode,
        llm_provider=session.llm_provider,
        stt_provider=session.stt_provider,
        tts_provider=session.tts_provider,
        questions=session.questions,
        current_index=session.current_index,
        status=session.status,
        turns=session.turns,
        active_followup_count=session.active_followup_count,
        last_intent=session.last_intent,
        analysis=session.analysis,
        rounds=session.rounds,
        agent_notes=session.agent_notes,
        created_at=session.created_at,
        has_report=bool(session.report),
    )


def _provider_status() -> ProviderStatus:
    settings = get_settings()
    llm = available_llm(settings)
    return ProviderStatus(
        stt=available_stt(settings),
        tts=available_tts(settings),
        llm=llm,
        llm_configured=any(v for k, v in llm.items() if k != "mock" and v) or bool(settings.llm_api_key),
        defaults={
            "stt": settings.default_stt_provider,
            "tts": settings.default_tts_provider,
            "llm": settings.default_llm_provider,
            "resume_parser": settings.default_resume_parser,
        },
    )


@router.get("/health")
def health() -> dict:
    return {"ok": True, "service": "open-interview", "providers": _provider_status()}


@router.get("/providers", response_model=ProviderStatus)
def providers() -> ProviderStatus:
    return _provider_status()


@router.get("/roles")
def roles() -> dict:
    return {
        "roles": ROLE_PRESETS,
        "role_to_pack": ROLE_TO_PACK,
        "pack_to_role": PACK_TO_ROLE,
        "packs_by_role": {role["id"]: packs_for_role(role["id"]) for role in ROLE_PRESETS},
    }


@router.get("/models")
async def models(live: bool = False) -> dict:
    catalog = {k: list(v) for k, v in LLM_MODEL_CATALOG.items()}
    if live:
        settings = get_settings()
        catalog["openrouter"] = await live_openrouter_models(settings)
    return {
        "models": catalog,
        "verified": "2026-12-10",
        "notes": {
            "broken_removed": ["openrouter/google/gemini-2.0-flash-001", "gpt-4o-mini as default"],
            "openrouter_preferred": "deepseek/deepseek-v4.1-flash-1017",
            "openai_preferred": "gpt-6.2-sol",
            "ollama_preferred": "qwen3.5",
        },
    }


@router.get("/parsers")
def parsers() -> dict:
    return {"parsers": available_parsers(get_settings())}


@router.get("/packs")
def packs() -> dict:
    items = [
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "duration_minutes": p.duration_minutes,
            "modes": p.modes,
            "role": p.role,
            "experience": p.experience,
            "rounds": p.rounds,
            "allow_custom_role": p.allow_custom_role,
            "source": p.source,
            # Folder packs are hand-written; catalog packs are assembled from shared templates.
            "depth": "curated" if p.source == "folder" else "starter",
            "question_bank_size": len(p.warmup) + len(p.questions) + len(p.closing),
            "suggested_role_id": PACK_TO_ROLE.get(p.id, "other"),
        }
        for p in list_packs()
    ]
    return {"packs": items, "role_to_pack": ROLE_TO_PACK}


@router.post("/resume/parse")
async def parse_resume_route(
    file: UploadFile = File(...),
    parser: str = Form("basic"),
    nvidia_api_key: str = Form(""),
) -> dict:
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Resume file is larger than 10 MB")
    settings = get_settings()
    if nvidia_api_key:
        settings = ProviderCredentials(nvidia_api_key=nvidia_api_key).merged_settings(settings)
    try:
        result = parse_resume(settings, data, filename=file.filename or "resume.pdf", parser=parser)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return result


@router.post("/providers/verify")
def verify_providers(body: VerifyProvidersRequest) -> dict:
    """Ping the selected LLM (and require voice keys) before entering a room."""
    settings = _creds_from_model(body.credentials).merged_settings(get_settings())
    if body.llm_model:
        settings = settings.model_copy(update={"interviewer_model": body.llm_model})
    try:
        llm = verify_llm(settings, provider=body.llm_provider, model_override=body.llm_model)
        stt = verify_voice_key(settings, kind="stt", provider=body.stt_provider.value)
        tts = verify_voice_key(settings, kind="tts", provider=body.tts_provider.value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "llm": llm, "stt": stt, "tts": tts}


@router.post("/sessions", response_model=SessionPublic)
def create_session(body: CreateSessionRequest) -> SessionPublic:
    settings = _creds_from_model(body.credentials).merged_settings(get_settings())
    if body.llm_model:
        settings = settings.model_copy(update={"interviewer_model": body.llm_model})

    if body.require_verified:
        try:
            verify_llm(settings, provider=body.llm_provider, model_override=body.llm_model)
            verify_voice_key(settings, kind="stt", provider=body.stt_provider.value)
            verify_voice_key(settings, kind="tts", provider=body.tts_provider.value)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        questions, pack, plan = plan_questions(
            settings,
            pack_id=body.pack_id,
            role=body.role.strip(),
            level=body.level,
            track=body.track,
            resume_text=body.resume_text.strip(),
            job_description=body.job_description.strip(),
            count=body.question_count,
            mode=body.mode,
            llm_provider=body.llm_provider,
        )
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    session = store.create(
        role=body.role.strip(),
        level=body.level,
        track=body.track,
        pack_id=body.pack_id,
        mode=body.mode,
        job_description=body.job_description.strip(),
        resume_text=body.resume_text.strip(),
        stt_provider=body.stt_provider,
        tts_provider=body.tts_provider,
        llm_provider=body.llm_provider,
        llm_model=body.llm_model or body.credentials.llm_model,
        user_id=body.user_id,
        questions=questions,
        policy=pack.policy,
        status="in_progress",
        analysis=plan.analysis,
        rounds=plan.rounds,
        agent_notes=plan.agent_notes,
        runtime_settings=settings,
    )
    return _public(session)


@router.get("/sessions", response_model=list[SessionSummary])
def list_sessions(user_id: str = "local", limit: int = 30) -> list[SessionSummary]:
    return [
        SessionSummary(
            id=s.id,
            role=s.role,
            pack_id=s.pack_id,
            mode=s.mode,
            status=s.status,
            created_at=s.created_at,
            overall=(s.report or {}).get("overall"),
        )
        for s in store.list_for_user(user_id, limit=max(1, min(limit, 100)))
    ]


@router.get("/sessions/{session_id}", response_model=SessionPublic)
def get_session(session_id: str) -> SessionPublic:
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return _public(session)


@router.get("/sessions/{session_id}/current", response_model=Question)
def current_question(session_id: str) -> Question:
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.current_index >= len(session.questions):
        raise HTTPException(status_code=400, detail="Interview already complete")
    return session.questions[session.current_index]


@router.post("/sessions/{session_id}/answer", response_model=AnswerResponse)
def submit_answer(session_id: str, body: AnswerRequest) -> AnswerResponse:
    session = store.get(session_id)
    settings = _session_settings(session) if session else get_settings()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.current_index >= len(session.questions):
        raise HTTPException(status_code=400, detail="Interview already complete")

    question = session.questions[session.current_index]
    answer = body.answer_text.strip()
    seconds = float(body.answer_seconds or 0)

    existing = next((t for t in session.turns if t.question_id == question.id), None)
    if existing:
        # This answer responds to the follow-up asked last.
        prompt = existing.follow_ups[-1] if session.active_followup_count and existing.follow_ups else question.prompt
        existing.answer = f"{existing.answer}\n\n{answer}".strip() if existing.answer else answer
        existing.exchanges.append(
            Exchange(prompt=prompt, answer=answer, seconds=seconds, is_follow_up=prompt != question.prompt)
        )
        existing.seconds += seconds
    else:
        existing = Turn(
            question_id=question.id,
            question=question.prompt,
            answer=answer,
            follow_ups=[],
            competency=question.competency,
            kind=question.kind,
            intents=[],
            exchanges=[Exchange(prompt=question.prompt, answer=answer, seconds=seconds)],
            seconds=seconds,
        )
        session.turns.append(existing)

    decision = None
    if body.request_follow_up:
        decision = decide_follow_up(
            settings,
            question=question,
            answer=answer,
            followup_count=session.active_followup_count,
            policy=session.policy,
            mode=session.mode,
            llm_provider=session.llm_provider,
            resume_text=session.resume_text,
        )
        session.last_intent = decision.intent.value
        existing.intents.append(decision.intent.value)

        if decision.intent != InterviewerIntent.advance and decision.follow_up:
            session.active_followup_count += 1
            existing.follow_ups.append(decision.follow_up)
            store.save(session)
            return AnswerResponse(
                transcript=answer,
                follow_up=decision.follow_up,
                intent=decision.intent.value,
                reason=decision.reason,
                next_question=question,
                done=False,
                session=_public(session),
            )

    # Advance
    session.active_followup_count = 0
    session.last_intent = (decision.intent.value if decision else InterviewerIntent.advance.value)
    session.current_index += 1
    done = session.current_index >= len(session.questions)
    session.status = "complete" if done else "in_progress"
    store.save(session)
    next_q = None if done else session.questions[session.current_index]
    return AnswerResponse(
        transcript=answer,
        follow_up=None,
        intent=session.last_intent,
        reason=decision.reason if decision else "Advance",
        next_question=next_q,
        done=done,
        session=_public(session),
    )


@router.post("/sessions/{session_id}/transcribe")
async def transcribe_answer(session_id: str, file: UploadFile = File(...)) -> dict:
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    settings = _session_settings(session)
    audio = await file.read()
    if not audio:
        raise HTTPException(status_code=400, detail="Empty audio")
    try:
        result = await transcribe(
            settings,
            session.stt_provider,
            audio,
            filename=file.filename or "answer.webm",
            mime_type=file.content_type or "audio/webm",
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"STT failed ({session.stt_provider}): {exc}") from exc
    return {"text": result.text, "provider": result.provider}


@router.post("/sessions/{session_id}/speak")
async def speak_text(session_id: str, body: SpeakRequest) -> Response:
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    settings = _session_settings(session)
    provider = body.provider or session.tts_provider
    try:
        result = await speak(settings, provider, body.text)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"TTS failed ({provider}): {exc}") from exc
    return Response(content=result.audio, media_type=result.mime_type)


_report_locks: dict[str, threading.Lock] = {}
_report_locks_guard = threading.Lock()


def _report_lock(session_id: str) -> threading.Lock:
    """Concurrent report requests (e.g. React StrictMode) must not score twice."""
    with _report_locks_guard:
        return _report_locks.setdefault(session_id, threading.Lock())


@router.post("/sessions/{session_id}/report", response_model=Report)
def finalize_report(session_id: str, force: bool = False) -> Report:
    """Score the session once. Repeat calls return the stored report unless force=true.

    Skill memory is updated only the first time, so refreshing the report page
    (or React StrictMode's double effects) cannot double-count practice.
    """
    with _report_lock(session_id):
        return _score_session(session_id, force)


def _score_session(session_id: str, force: bool) -> Report:
    session = store.get(session_id)
    settings = _session_settings(session) if session else get_settings()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.turns:
        raise HTTPException(status_code=400, detail="No answers to score yet")
    if session.report and not force:
        return Report(**session.report)

    report = evaluation.evaluate_session(
        settings,
        role=session.role,
        turns=session.turns,
        resume_text=session.resume_text,
        job_description=session.job_description,
        llm_provider=session.llm_provider,
        pack_id=session.pack_id,
    )

    competencies: list[tuple[str, int, list[str]]] = []
    for ev in report.turn_evidence:
        missing = []
        for item in ev.items:
            missing.extend(item.missing)
        score = (ev.technical_score + ev.communication_score) // 2
        competencies.append((ev.competency, score, missing))

    if not session.skills_applied:
        skill_memory.apply_report(
            settings,
            user_id=session.user_id,
            competencies=competencies,
            drills=report.drills,
        )
        session.skills_applied = True

    session.report = report.model_dump()
    session.status = "scored"
    store.save(session)
    return report


@router.get("/sessions/{session_id}/report", response_model=Report)
def get_report(session_id: str) -> Report:
    session = store.get(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    if not session.report:
        raise HTTPException(status_code=404, detail="Report not ready")
    return Report(**session.report)


@router.get("/skills/{user_id}")
def skills(user_id: str) -> dict:
    settings = get_settings()
    return skill_memory.get_profile(settings, user_id).model_dump()


@router.post("/insights/jd")
def jd_insights(body: JdInsightsRequest) -> dict:
    """Paste a company JD → topics, question types, and a prep roadmap."""
    settings = _creds_from_model(body.credentials).merged_settings(get_settings())
    if body.llm_model:
        settings = settings.model_copy(update={"evaluator_model": body.llm_model})
    provider = body.llm_provider
    if not isinstance(provider, LlmProvider):
        try:
            provider = LlmProvider(str(provider))
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=f"Unknown llm_provider: {provider}") from exc
    try:
        return analyze_job_description(
            settings,
            job_description=body.job_description,
            role_hint=body.role_hint.strip(),
            level=body.level.value,
            llm_provider=provider,
            llm_model=body.llm_model,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/drills/{drill_id}/complete")
def complete_drill(drill_id: str, body: CompleteDrillRequest) -> dict:
    settings = get_settings()
    try:
        profile = skill_memory.complete_drill(settings, drill_id, body.user_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return profile.model_dump()
