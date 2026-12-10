from __future__ import annotations

import io
import math
import struct
import wave

from fastapi.testclient import TestClient

from app.main import app
from app.services.packs import list_packs
from app.services.interview_policy import decide_follow_up, InterviewerIntent
from app.services.packs import PackPolicy
from app.models import PracticeMode, Question
from app.config import get_settings
from app.services.providers.llm_router import LlmProvider

client = TestClient(app)


def _tiny_wav() -> bytes:
    buf = io.BytesIO()
    rate = 16000
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        frames = b"".join(
            struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / rate))) for i in range(rate // 5)
        )
        wf.writeframes(frames)
    return buf.getvalue()


def test_packs_loaded():
    from app.services.packs import list_packs as lp

    lp.cache_clear()
    packs = list_packs()
    ids = {p.id for p in packs}
    assert "resume-defence" in ids
    assert "behavioral-star" in ids
    assert "backend-fresher-theory" in ids
    assert "ai-engineer" in ids
    assert "ml-engineer" in ids
    assert "custom-other" in ids
    assert "campus-hr" in ids
    assert len(packs) >= 20


def test_roles_and_parsers_endpoints():
    roles = client.get("/api/roles")
    assert roles.status_code == 200
    body = roles.json()
    assert any(r["id"] == "other" for r in body["roles"])
    assert body["role_to_pack"]["ai-engineer"] == "ai-engineer"
    assert body["packs_by_role"]["ai-engineer"]["primary"] == ["ai-engineer"]
    parsers = client.get("/api/parsers")
    assert parsers.status_code == 200
    assert "basic" in parsers.json()["parsers"]
    assert "docling" in parsers.json()["parsers"]
    assert "nvidia" in parsers.json()["parsers"]


def test_jd_insights_heuristic():
    jd = (
        "About Nova Labs\n"
        "We are hiring an AI Engineer to build RAG systems, evaluate LLMs, "
        "and ship production GenAI features. Requirements: Python, TypeScript, "
        "vector search. Nice to have: Kubernetes. You will collaborate with product "
        "and own latency, safety, and retrieval quality end to end."
    )
    res = client.post(
        "/api/insights/jd",
        json={"job_description": jd, "llm_provider": "mock", "level": "mid"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["detected_role"]["id"] == "ai-engineer"
    assert body["suggested_pack"]["id"] == "ai-engineer"
    assert body["topics"]
    assert body["roadmap"]
    assert body["question_types"]
    assert body["interview_format"]
    assert body["checklist"]
    assert body["company_profile"]["must_haves"]
    assert "RAG" in body["summary"] or "AI" in body["summary"]
    assert " a AI " not in body["summary"]
    assert "an AI Engineer" in body["summary"] or "AI Engineer" in body["summary"]
    assert body["company_profile"].get("name")


def test_models_catalog_excludes_dead_ids():
    models = client.get("/api/models")
    assert models.status_code == 200
    catalog = models.json()["models"]
    openrouter_ids = {m["id"] for m in catalog["openrouter"]}
    assert "openrouter/deepseek/deepseek-v4.1-flash-1017" in openrouter_ids
    assert "openrouter/google/gemini-2.0-flash-001" not in openrouter_ids
    assert "openrouter/openai/gpt-4o-mini" not in openrouter_ids
    openai_ids = {m["id"] for m in catalog["openai"]}
    assert "gpt-6.2-sol" in openai_ids
    ollama_ids = {m["id"] for m in catalog["ollama"]}
    assert "qwen3.5" in ollama_ids
    assert "llama3.2" not in ollama_ids


def test_health_and_providers():
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["ok"] is True
    assert body["providers"]["stt"]["mock"] is True
    assert body["providers"]["llm"]["mock"] is True


def test_policy_short_answer_clarifies():
    settings = get_settings()
    q = Question(id="1", kind="technical", prompt="Explain indexes", competency="databases", follow_up_hint="Talk about writes")
    decision = decide_follow_up(
        settings,
        question=q,
        answer="Indexes are fast.",
        followup_count=0,
        policy=PackPolicy(max_followups=3, allow_hints=True, allow_hints_in_mock=False),
        mode=PracticeMode.mock,
        llm_provider=LlmProvider.mock,
    )
    assert decision.intent in (InterviewerIntent.clarify, InterviewerIntent.probe)
    assert decision.follow_up


def test_policy_mock_no_coach_hints_on_deep_answer():
    settings = get_settings()
    q = Question(id="1", kind="technical", prompt="Explain indexes", competency="databases", follow_up_hint="Talk about writes")
    answer = (
        "An index is a data structure that speeds reads by avoiding full scans. "
        "I avoid indexes on low-selectivity columns and write-heavy tables because "
        "each insert must maintain the structure. EXPLAIN shows whether the planner uses it."
    )
    decision = decide_follow_up(
        settings,
        question=q,
        answer=answer,
        followup_count=0,
        policy=PackPolicy(max_followups=3, allow_hints=True, allow_hints_in_mock=False),
        mode=PracticeMode.mock,
        llm_provider=LlmProvider.mock,
    )
    assert decision.intent == InterviewerIntent.advance
    assert decision.follow_up is None


def test_verify_mock_providers():
    res = client.post(
        "/api/providers/verify",
        json={
            "llm_provider": "mock",
            "stt_provider": "mock",
            "tts_provider": "mock",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["llm"]["provider"] == "mock"


def test_create_session_rejects_empty_materials():
    res = client.post(
        "/api/sessions",
        json={
            "role": "Backend Engineer",
            "level": "mid",
            "track": "technical",
            "pack_id": "backend-fresher-theory",
            "mode": "mock",
            "job_description": "short",
            "resume_text": "short",
            "question_count": 3,
            "stt_provider": "mock",
            "tts_provider": "mock",
            "llm_provider": "mock",
        },
    )
    assert res.status_code == 422


def test_full_mock_interview_loop_with_pack():
    created = client.post(
        "/api/sessions",
        json={
            "role": "Backend Engineer",
            "level": "mid",
            "track": "technical",
            "pack_id": "backend-fresher-theory",
            "mode": "mock",
            "job_description": "Build APIs, own reliability and ship carefully.",
            "resume_text": "Built FastAPI services and owned on-call for payment APIs.",
            "question_count": 3,
            "stt_provider": "mock",
            "tts_provider": "mock",
            "llm_provider": "mock",
        },
    )
    assert created.status_code == 200, created.text
    session = created.json()
    session_id = session["id"]
    assert session["pack_id"] == "backend-fresher-theory"
    assert session["mode"] == "mock"
    assert len(session["questions"]) == 3

    spoken = client.post(f"/api/sessions/{session_id}/speak", json={"text": session["questions"][0]["prompt"]})
    assert spoken.status_code == 200
    assert len(spoken.content) > 100

    transcribed = client.post(
        f"/api/sessions/{session_id}/transcribe",
        files={"file": ("answer.wav", _tiny_wav(), "audio/wav")},
    )
    assert transcribed.status_code == 200
    # Mock STT must not invent a pre-filled answer
    assert transcribed.json()["text"] == ""

    # Typed answers so mock policy advances instead of probing forever
    rich = (
        "I owned the design, measured support tickets before and after, "
        "and would revisit the cache invalidation trade-off under 10x load."
    )

    for index in range(3):
        answered = client.post(
            f"/api/sessions/{session_id}/answer",
            json={"answer_text": f"{rich} detail {index}", "request_follow_up": True},
        )
        assert answered.status_code == 200, answered.text
        payload = answered.json()
        # May get one follow-up; keep answering until advance
        guard = 0
        while payload.get("follow_up") and guard < 4:
            answered = client.post(
                f"/api/sessions/{session_id}/answer",
                json={
                    "answer_text": rich + " Follow-up with concrete ownership and trade-offs explained clearly.",
                    "request_follow_up": True,
                },
            )
            assert answered.status_code == 200
            payload = answered.json()
            guard += 1
        if index < 2:
            assert payload["done"] is False
        else:
            assert payload["done"] is True

    report = client.post(f"/api/sessions/{session_id}/report")
    assert report.status_code == 200, report.text
    body = report.json()
    assert 0 <= body["overall"] <= 100
    assert body["turn_evidence"]
    assert body["drills"]
    assert body["turn_evidence"][0]["items"][0]["quote"]

    skills = client.get("/api/skills/local")
    assert skills.status_code == 200
    profile = skills.json()
    assert profile["skills"] or profile["pending_drills"]

    drill_id = body["drills"][0]["id"]
    done = client.post(f"/api/drills/{drill_id}/complete", json={"user_id": "local"})
    assert done.status_code == 200


def test_resume_defence_session():
    created = client.post(
        "/api/sessions",
        json={
            "role": "ML Engineer",
            "level": "junior",
            "track": "resume_defence",
            "pack_id": "resume-defence",
            "mode": "learn",
            "resume_text": (
                "Developed an AI-powered document retrieval system achieving 94% Recall@10. "
                "Built FastAPI services and led migration reducing latency 40%."
            ),
                "job_description": "ML platform team building retrieval and serving systems.",
            "question_count": 4,
            "stt_provider": "mock",
            "tts_provider": "mock",
            "llm_provider": "mock",
        },
    )
    assert created.status_code == 200, created.text
    session = created.json()
    assert any("94%" in q["prompt"] or "Recall" in q["prompt"] or "latency" in q["prompt"] for q in session["questions"])
