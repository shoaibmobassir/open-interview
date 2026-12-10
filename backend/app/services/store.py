from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.models import Level, PracticeMode, Question, SttProvider, Track, TtsProvider, Turn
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
    runtime_settings: Any | None = None
    report: dict[str, Any] | None = None


class SessionStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, Session] = {}

    def create(self, **kwargs: Any) -> Session:
        session_id = str(uuid.uuid4())
        session = Session(id=session_id, **kwargs)
        with self._lock:
            self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> Session | None:
        with self._lock:
            return self._sessions.get(session_id)

    def save(self, session: Session) -> Session:
        with self._lock:
            self._sessions[session.id] = session
        return session


store = SessionStore()
