from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.services.providers.llm_router import LlmProvider


class Level(str, Enum):
    intern = "intern"
    junior = "junior"
    mid = "mid"
    senior = "senior"
    staff = "staff"


class Track(str, Enum):
    mixed = "mixed"
    behavioral = "behavioral"
    technical = "technical"
    resume_defence = "resume_defence"


class PracticeMode(str, Enum):
    learn = "learn"
    drill = "drill"
    mock = "mock"


class SttProvider(str, Enum):
    mock = "mock"
    deepgram = "deepgram"
    cartesia = "cartesia"
    elevenlabs = "elevenlabs"


class TtsProvider(str, Enum):
    mock = "mock"
    deepgram = "deepgram"
    cartesia = "cartesia"
    elevenlabs = "elevenlabs"


class ProviderCredentialsModel(BaseModel):
    deepseek_api_key: str = ""
    openrouter_api_key: str = ""
    groq_api_key: str = ""
    openai_api_key: str = ""
    deepgram_api_key: str = ""
    cartesia_api_key: str = ""
    elevenlabs_api_key: str = ""
    nvidia_api_key: str = ""
    llm_model: str = ""
    evaluator_model: str = ""
    ollama_base_url: str = ""


class ResumeParser(str, Enum):
    basic = "basic"
    docling = "docling"
    nvidia = "nvidia"


class Question(BaseModel):
    id: str
    kind: str
    prompt: str
    competency: str
    follow_up_hint: str = ""
    claim_text: str = ""
    round: str = ""
    time_limit_seconds: int = 0


class Exchange(BaseModel):
    """One prompt (main question or follow-up) and the candidate's answer to it."""

    prompt: str
    answer: str
    seconds: float = 0
    is_follow_up: bool = False


class Turn(BaseModel):
    question_id: str
    question: str
    answer: str  # all answers for this question, joined (kept for older clients)
    follow_ups: list[str] = Field(default_factory=list)
    competency: str = "general"
    kind: str = "technical"
    intents: list[str] = Field(default_factory=list)
    exchanges: list[Exchange] = Field(default_factory=list)
    seconds: float = 0


class CreateSessionRequest(BaseModel):
    role: str = Field(min_length=2, max_length=120)
    level: Level = Level.mid
    track: Track = Track.mixed
    pack_id: str = Field(min_length=1)
    mode: PracticeMode = PracticeMode.mock
    job_description: str = Field(min_length=20, max_length=20000)
    resume_text: str = Field(min_length=20, max_length=50000)
    question_count: int = Field(default=6, ge=3, le=12)
    stt_provider: SttProvider = SttProvider.mock
    tts_provider: TtsProvider = TtsProvider.mock
    llm_provider: LlmProvider = LlmProvider.mock
    llm_model: str = ""
    resume_parser: ResumeParser = ResumeParser.basic
    credentials: ProviderCredentialsModel = Field(default_factory=ProviderCredentialsModel)
    user_id: str = "local"
    require_verified: bool = True


class SessionPublic(BaseModel):
    id: str
    role: str
    level: Level
    track: Track
    pack_id: str
    mode: PracticeMode
    llm_provider: LlmProvider
    stt_provider: SttProvider
    tts_provider: TtsProvider
    questions: list[Question]
    current_index: int
    status: str
    turns: list[Turn] = Field(default_factory=list)
    active_followup_count: int = 0
    last_intent: str = ""
    analysis: str = ""
    rounds: list[str] = Field(default_factory=list)
    agent_notes: list[str] = Field(default_factory=list)
    created_at: float = 0
    has_report: bool = False


class SessionSummary(BaseModel):
    id: str
    role: str
    pack_id: str
    mode: PracticeMode
    status: str
    created_at: float
    overall: int | None = None


class AnswerRequest(BaseModel):
    answer_text: str = Field(min_length=1, max_length=20000)
    request_follow_up: bool = True
    # Time the candidate spent on this answer, measured by the client. Optional.
    answer_seconds: float | None = Field(default=None, ge=0, le=3600)


class AnswerResponse(BaseModel):
    transcript: str
    follow_up: str | None = None
    intent: str = "advance"
    reason: str = ""
    next_question: Question | None = None
    done: bool = False
    session: SessionPublic


class ScoreDimension(BaseModel):
    name: str
    score: int
    note: str


class Drill(BaseModel):
    id: str
    competency: str
    prompt: str
    why: str = ""


class EvidenceItem(BaseModel):
    demonstrated: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    quote: str = ""
    recommended_drill: Drill


class TurnEvidence(BaseModel):
    question_id: str
    question: str
    competency: str
    technical_score: int
    communication_score: int
    items: list[EvidenceItem] = Field(default_factory=list)
    seconds: float = 0
    words: int = 0


class Report(BaseModel):
    overall: int
    summary: str
    dimensions: list[ScoreDimension]
    strengths: list[str]
    gaps: list[str]
    next_steps: list[str]
    model_answers: list[dict[str, str]] = Field(default_factory=list)
    turn_evidence: list[TurnEvidence] = Field(default_factory=list)
    drills: list[Drill] = Field(default_factory=list)
    # "llm" when an evaluator model scored it; "signals" for the offline heuristic.
    scoring: str = "signals"
    scored_at: float = 0


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    provider: TtsProvider | None = None


class ProviderStatus(BaseModel):
    stt: dict[str, bool]
    tts: dict[str, bool]
    llm: dict[str, bool]
    llm_configured: bool
    defaults: dict[str, str]


class SkillNode(BaseModel):
    competency: str
    mastery: float
    evidence: list[dict[str, Any]] = Field(default_factory=list)
    failure_patterns: list[str] = Field(default_factory=list)
    last_evaluated: float = 0
    next_review: float = 0
    consistency: float = 0.5


class SkillProfile(BaseModel):
    user_id: str
    skills: list[SkillNode] = Field(default_factory=list)
    focus: list[str] = Field(default_factory=list)
    pending_drills: list[Drill] = Field(default_factory=list)


class CompleteDrillRequest(BaseModel):
    user_id: str = "local"


class JdInsightsRequest(BaseModel):
    job_description: str = Field(min_length=40, max_length=20000)
    role_hint: str = ""
    level: Level = Level.mid
    llm_provider: LlmProvider = LlmProvider.mock
    llm_model: str = ""
    credentials: ProviderCredentialsModel = Field(default_factory=ProviderCredentialsModel)


class VerifyProvidersRequest(BaseModel):
    llm_provider: LlmProvider = LlmProvider.mock
    llm_model: str = ""
    stt_provider: SttProvider = SttProvider.mock
    tts_provider: TtsProvider = TtsProvider.mock
    credentials: ProviderCredentialsModel = Field(default_factory=ProviderCredentialsModel)


class Health(BaseModel):
    ok: bool
    service: str
    providers: ProviderStatus
    extras: dict[str, Any] = Field(default_factory=dict)
