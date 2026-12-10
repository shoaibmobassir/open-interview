"""Scoring honesty, report idempotency, exchange pairing and persistence."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import app
from app.models import Turn
from app.services import answer_signals, evaluation
from app.services.credentials import ProviderCredentials
from app.services.evaluation import _clamp_score, evaluate_session
from app.services.packs import get_pack, list_packs
from app.services.providers.llm_router import LlmProvider
from app.services.store import store

client = TestClient(app)

GOOD = (
    "When I was on the payments team, our checkout API timed out under load. I profiled it and found "
    "an N+1 query, so I added a batched lookup instead of caching, because cache invalidation on prices "
    "was risky. Latency dropped from 900ms to 180ms at p95. In hindsight I would add a load test earlier."
)


def _create(pack_id: str = "behavioral-star", count: int = 3) -> dict:
    res = client.post(
        "/api/sessions",
        json={
            "role": "Backend Engineer",
            "level": "junior",
            "pack_id": pack_id,
            "mode": "mock",
            "job_description": "Build APIs, own reliability and ship carefully.",
            "resume_text": "Built FastAPI services and owned on-call for payment APIs.",
            "question_count": count,
            "llm_provider": "mock",
        },
    )
    assert res.status_code == 200, res.text
    return res.json()


def _finish(session_id: str, text: str = GOOD) -> None:
    for _ in range(40):
        res = client.post(
            f"/api/sessions/{session_id}/answer",
            json={"answer_text": text, "answer_seconds": 70},
        )
        assert res.status_code == 200, res.text
        if res.json()["done"]:
            return
    raise AssertionError("interview never finished")


def test_signals_do_not_reward_rambling():
    rambling = " ".join(["Basically we kind of just did the thing and it was fine I think."] * 40)
    long_turn = Turn(question_id="a" * 8, question="Tell me about a conflict", answer=rambling, kind="behavioral")
    good_turn = Turn(question_id="b" * 8, question="Tell me about a conflict", answer=GOOD * 1, kind="behavioral")
    long_ev, long_sig = evaluation._signals_turn(long_turn)
    good_ev, _ = evaluation._signals_turn(good_turn)
    assert long_sig.length_fit == "long"
    assert good_ev.communication_score > long_ev.communication_score
    assert good_ev.technical_score > long_ev.technical_score
    assert "60-second" in long_ev.items[0].recommended_drill.prompt


def test_evidence_quote_is_verbatim():
    quote = answer_signals.evidence_sentence(GOOD)
    assert answer_signals.is_verbatim(quote, GOOD)
    assert "180ms" in quote or "900ms" in quote


def test_clamp_score():
    assert _clamp_score(0, 60) == 0
    assert _clamp_score("85/100", 60) == 85
    assert _clamp_score("8/10", 60) == 80
    assert _clamp_score("7/100", 60) == 7
    assert _clamp_score(140, 60) == 100
    assert _clamp_score("great", 60) == 60
    assert _clamp_score(None, 55) == 55


def test_llm_quotes_are_checked_and_skipped_turns_kept(monkeypatch):
    turns = [
        Turn(question_id="q1-aaaaaaaa", question="Q1", answer=GOOD, kind="behavioral"),
        Turn(question_id="q2-bbbbbbbb", question="Q2", answer="Short answer about indexes.", kind="technical"),
    ]

    def fake_chat_json(*_args, **_kwargs):
        return {
            "overall": "72/100",
            "summary": "ok",
            "turns": [
                {
                    "question_id": "q1-aaaaaaaa",
                    "technical_score": 0,
                    "communication_score": "90",
                    "quote": "I single-handedly rebuilt the company",  # not in the answer
                    "demonstrated": ["x"],
                    "missing": ["y"],
                }
            ],
        }

    monkeypatch.setattr(evaluation, "chat_json", fake_chat_json)
    report = evaluate_session(
        Settings(),
        role="Backend",
        turns=turns,
        resume_text="",
        job_description="",
        llm_provider=LlmProvider.openai,
        pack_id="behavioral-star",
    )
    assert report.scoring == "llm"
    assert report.overall == 72
    assert len(report.turn_evidence) == 2  # the skipped turn is kept, not dropped
    first = report.turn_evidence[0]
    assert first.technical_score == 0  # a real zero is not replaced by a default
    assert first.communication_score == 90
    assert answer_signals.is_verbatim(first.items[0].quote, GOOD)


def test_answers_pair_with_follow_ups_and_record_time():
    session = _create(count=3)
    sid = session["id"]
    first = client.post(f"/api/sessions/{sid}/answer", json={"answer_text": "We did it.", "answer_seconds": 12})
    body = first.json()
    assert body["follow_up"], "a two-word answer should get a follow-up"
    client.post(f"/api/sessions/{sid}/answer", json={"answer_text": GOOD, "answer_seconds": 65})
    turn = client.get(f"/api/sessions/{sid}").json()["turns"][0]
    assert len(turn["exchanges"]) == 2
    assert turn["exchanges"][1]["prompt"] == body["follow_up"]
    assert turn["exchanges"][1]["is_follow_up"] is True
    assert turn["seconds"] == 77


def test_report_is_scored_once_and_skills_not_double_counted():
    session = _create(count=3)
    sid = session["id"]
    _finish(sid)
    first = client.post(f"/api/sessions/{sid}/report").json()
    before = client.get("/api/skills/local").json()
    second = client.post(f"/api/sessions/{sid}/report").json()
    after = client.get("/api/skills/local").json()
    assert first["scored_at"] == second["scored_at"]
    assert first["scoring"] == "signals"
    evidence_count = lambda p: sum(len(s["evidence"]) for s in p["skills"])  # noqa: E731
    assert evidence_count(before) == evidence_count(after)
    rescored = client.post(f"/api/sessions/{sid}/report?force=true").json()
    assert rescored["scored_at"] >= first["scored_at"]
    assert evidence_count(client.get("/api/skills/local").json()) == evidence_count(after)


def test_sessions_survive_cache_loss_and_are_listed():
    session = _create(count=3)
    sid = session["id"]
    client.post(f"/api/sessions/{sid}/answer", json={"answer_text": GOOD})
    store._sessions.clear()  # simulate a restart
    reloaded = client.get(f"/api/sessions/{sid}")
    assert reloaded.status_code == 200
    assert reloaded.json()["turns"][0]["answer"] == GOOD
    listed = client.get("/api/sessions?user_id=local").json()
    assert any(s["id"] == sid for s in listed)


def test_questions_carry_time_budgets():
    session = _create(pack_id="backend-fresher-theory", count=4)
    assert all(q["time_limit_seconds"] > 0 for q in session["questions"])


def test_new_packs_load_and_are_labelled():
    list_packs.cache_clear()
    screen = get_pack("ai-screen")
    assert screen.policy.max_followups == 0
    coding = get_pack("ai-assisted-coding")
    assert any("```" in q.prompt for q in coding.questions)
    packs = {p["id"]: p for p in client.get("/api/packs").json()["packs"]}
    assert packs["ai-screen"]["depth"] == "curated"
    assert packs["ai-engineer"]["depth"] == "starter"


def test_ai_screen_never_follows_up():
    session = _create(pack_id="ai-screen", count=3)
    res = client.post(f"/api/sessions/{session['id']}/answer", json={"answer_text": "Short."})
    assert res.json()["follow_up"] is None


def test_client_base_url_can_be_disabled():
    locked = Settings(allow_client_base_url=False, ollama_base_url="http://127.0.0.1:11434")
    merged = ProviderCredentials(ollama_base_url="http://169.254.169.254/").merged_settings(locked)
    assert merged.ollama_base_url == "http://127.0.0.1:11434"
    open_ = Settings(allow_client_base_url=True)
    merged = ProviderCredentials(ollama_base_url="http://my-box:11434").merged_settings(open_)
    assert merged.ollama_base_url == "http://my-box:11434"


def test_no_pack_repeats_a_question_offline():
    for pack in list_packs():
        for count in (3, 6, 12):
            session = _create(pack_id=pack.id, count=count)
            prompts = [q["prompt"] for q in session["questions"]]
            assert len(prompts) >= 3, (pack.id, count)
            assert len(set(prompts)) == len(prompts), (pack.id, count, prompts)


def test_catalog_packs_ask_their_topic_questions():
    session = _create(pack_id="ai-engineer", count=6)
    text = " ".join(q["prompt"] for q in session["questions"]).lower()
    assert "rag" in text or "llm" in text or "hallucination" in text
