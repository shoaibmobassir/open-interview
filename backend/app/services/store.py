"""Interview sessions: in-memory cache backed by SQLite.

Sessions survive restarts so reports and history stay available. BYOK credentials
(``runtime_settings``) are never written to disk; after a restart an in-progress
session falls back to server-side settings.
"""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.config import get_settings
from app.models import Level, PracticeMode, Question, SttProvider, Track, TtsProvider, Turn
from app.services.datadir import data_path
from app.services.packs import PackPolicy
from app.services.providers.llm_router import LlmProvider


@dataclass
class Session:
    id: str
    role: str
    level: Level
    track: Track
    pack_id: str
    mode: PracticeMode
    job_description: str
    resume_text: str
    stt_provider: SttProvider
    tts_provider: TtsProvider
    llm_provider: LlmProvider
    llm_model: str
    user_id: str
    questions: list[Question]
    policy: PackPolicy
    current_index: int = 0
    status: str = "ready"
    turns: list[Turn] = field(default_factory=list)
    active_followup_count: int = 0
    last_intent: str = ""
    analysis: str = ""
    rounds: list[str] = field(default_factory=list)
    agent_notes: list[str] = field(default_factory=list)
    runtime_settings: Any | None = None  # memory only — holds BYOK keys
    report: dict[str, Any] | None = None
    skills_applied: bool = False
    created_at: float = field(default_factory=time.time)


def _to_row(session: Session) -> str:
    return json.dumps(
        {
            "id": session.id,
            "role": session.role,
            "level": session.level.value,
            "track": session.track.value,
            "pack_id": session.pack_id,
            "mode": session.mode.value,
            "job_description": session.job_description,
            "resume_text": session.resume_text,
            "stt_provider": session.stt_provider.value,
            "tts_provider": session.tts_provider.value,
            "llm_provider": session.llm_provider.value,
            "llm_model": session.llm_model,
            "user_id": session.user_id,
            "questions": [q.model_dump() for q in session.questions],
            "policy": session.policy.model_dump(),
            "current_index": session.current_index,
            "status": session.status,
            "turns": [t.model_dump() for t in session.turns],
            "active_followup_count": session.active_followup_count,
            "last_intent": session.last_intent,
            "analysis": session.analysis,
            "rounds": session.rounds,
            "agent_notes": session.agent_notes,
            "report": session.report,
            "skills_applied": session.skills_applied,
            "created_at": session.created_at,
        }
    )


def _from_row(raw: str) -> Session:
    d = json.loads(raw)
    return Session(
        id=d["id"],
        role=d["role"],
        level=Level(d["level"]),
        track=Track(d["track"]),
        pack_id=d["pack_id"],
        mode=PracticeMode(d["mode"]),
        job_description=d["job_description"],
        resume_text=d["resume_text"],
        stt_provider=SttProvider(d["stt_provider"]),
        tts_provider=TtsProvider(d["tts_provider"]),
        llm_provider=LlmProvider(d["llm_provider"]),
        llm_model=d.get("llm_model", ""),
        user_id=d.get("user_id", "local"),
        questions=[Question(**q) for q in d["questions"]],
        policy=PackPolicy(**d.get("policy", {})),
        current_index=d.get("current_index", 0),
        status=d.get("status", "ready"),
        turns=[Turn(**t) for t in d.get("turns", [])],
        active_followup_count=d.get("active_followup_count", 0),
        last_intent=d.get("last_intent", ""),
        analysis=d.get("analysis", ""),
        rounds=d.get("rounds", []),
        agent_notes=d.get("agent_notes", []),
        report=d.get("report"),
        skills_applied=d.get("skills_applied", False),
        created_at=d.get("created_at", 0.0),
    )


class SessionStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, Session] = {}

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(data_path(get_settings(), "sessions.sqlite3"))
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                created_at REAL NOT NULL,
                updated_at REAL NOT NULL,
                data TEXT NOT NULL
            )
            """
        )
        return conn

    def _persist(self, session: Session) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (id, user_id, created_at, updated_at, data)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET updated_at = excluded.updated_at, data = excluded.data
                """,
                (session.id, session.user_id, session.created_at, time.time(), _to_row(session)),
            )
        conn.close()

    def create(self, **kwargs: Any) -> Session:
        session = Session(id=str(uuid.uuid4()), **kwargs)
        with self._lock:
            self._sessions[session.id] = session
            self._persist(session)
        return session

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            cached = self._sessions.get(session_id)
            if cached:
                return cached
            conn = self._connect()
            row = conn.execute("SELECT data FROM sessions WHERE id = ?", (session_id,)).fetchone()
            conn.close()
            if not row:
                return None
            session = _from_row(row[0])
            self._sessions[session.id] = session
            return session

    def save(self, session: Session) -> Session:
        with self._lock:
            self._sessions[session.id] = session
            self._persist(session)
        return session

    def list_for_user(self, user_id: str, limit: int = 30) -> list[Session]:
        with self._lock:
            conn = self._connect()
            rows = conn.execute(
                "SELECT data FROM sessions WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
            conn.close()
        return [_from_row(r[0]) for r in rows]


store = SessionStore()
