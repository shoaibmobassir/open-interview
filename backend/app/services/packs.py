from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


def _resolve_packs_dir() -> Path:
    here = Path(__file__).resolve()
    candidates = [
        here.parents[3] / "interview-packs",  # repo root when running from source
        Path("/interview-packs"),  # docker image layout
        Path("/open-interview/interview-packs"),
        Path.cwd() / "interview-packs",
        Path.cwd().parent / "interview-packs",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


PACKS_DIR = _resolve_packs_dir()

TOPIC_QUESTIONS: dict[str, list[dict[str, str]]] = {
    "llms": [
        {"kind": "technical", "prompt": "How would you choose between fine-tuning and RAG for a domain Q&A product?", "competency": "llms", "follow_up_hint": "What evaluation metrics would convince you?"},
        {"kind": "technical", "prompt": "Explain how you would reduce hallucinations in a production LLM feature.", "competency": "reliability", "follow_up_hint": "Where do you put guardrails versus retrieval improvements?"},
    ],
    "rag": [
        {"kind": "technical", "prompt": "Walk me through a RAG pipeline you would ship, including chunking and retrieval choices.", "competency": "rag", "follow_up_hint": "How do you diagnose bad retrieval versus bad generation?"},
    ],
    "agents": [
        {"kind": "technical", "prompt": "When should a product use an agent loop versus a single LLM call?", "competency": "agents", "follow_up_hint": "How do you bound cost and failure modes?"},
    ],
    "evaluation": [
        {"kind": "technical", "prompt": "Design an offline + online evaluation plan for an AI feature.", "competency": "evaluation", "follow_up_hint": "What can go wrong if you only use LLM-as-judge?"},
    ],
    "training": [
        {"kind": "technical", "prompt": "How do you decide a model is ready to promote from experiment to production?", "competency": "mlops", "follow_up_hint": "Which metrics and failure cases matter most?"},
    ],
    "serving": [
        {"kind": "technical", "prompt": "Design a model serving path with latency and rollback in mind.", "competency": "serving", "follow_up_hint": "What happens when the model drifts?"},
    ],
    "sql": [
        {"kind": "technical", "prompt": "How do you approach a messy stakeholder analytics request end to end?", "competency": "analytics", "follow_up_hint": "Give a concrete SQL or metric definition example."},
    ],
    "ci-cd": [
        {"kind": "technical", "prompt": "Describe a CI/CD pipeline you would trust for weekly production releases.", "competency": "devops", "follow_up_hint": "Where do you put canaries and rollbacks?"},
    ],
    "threat-model": [
        {"kind": "technical", "prompt": "Threat-model a typical web API that stores user PII.", "competency": "security", "follow_up_hint": "Which control would you implement first and why?"},
    ],
    "prioritization": [
        {"kind": "case", "prompt": "You have three promising features and one engineer for a quarter. How do you prioritize?", "competency": "product-sense", "follow_up_hint": "What evidence would change your ranking?"},
    ],
    "requirements": [
        {"kind": "system_design", "prompt": "Design a URL shortener. Start with requirements and clarify assumptions.", "competency": "system-design", "follow_up_hint": "Where are the first bottlenecks at 10x traffic?"},
    ],
    "introduction": [
        {"kind": "hr", "prompt": "Tell me about yourself and why you are a fit for this role.", "competency": "communication", "follow_up_hint": "What do you want to learn in the first six months?"},
        {"kind": "hr", "prompt": "What are your strengths and one area you are actively improving?", "competency": "self-awareness", "follow_up_hint": "Give a recent example of that improvement."},
    ],
    "motivation": [
        {"kind": "hr", "prompt": "Why this company and this role, not a generic similar one?", "competency": "motivation", "follow_up_hint": "What specifically in the JD resonated?"},
    ],
    "teamwork": [
        {"kind": "behavioral", "prompt": "Tell me about a conflict on a team project and how you handled it.", "competency": "collaboration", "follow_up_hint": "What would you do differently now?"},
    ],
    "dsa": [
        {"kind": "technical", "prompt": "Explain how you would approach an unfamiliar coding problem out loud before writing code.", "competency": "problem-solving", "follow_up_hint": "How do you recover if your first approach fails?"},
    ],
    "structure": [
        {"kind": "case", "prompt": "A consumer app's retention dropped 15% month over month. How would you structure the investigation?", "competency": "case-structure", "follow_up_hint": "What analyses would you run first?"},
    ],
    "custom": [
        {"kind": "technical", "prompt": "What is the hardest problem in your target role, and how have you prepared for it?", "competency": "role-fit", "follow_up_hint": "Connect this to something on your resume."},
    ],
}

ROUND_DEFAULTS: dict[str, list[dict[str, str]]] = {
    "hr": TOPIC_QUESTIONS["introduction"] + TOPIC_QUESTIONS["motivation"],
    "behavioral": TOPIC_QUESTIONS["teamwork"]
    + [
        {
            "kind": "behavioral",
            "prompt": "Describe a time you owned a mistake and recovered trust.",
            "competency": "ownership",
            "follow_up_hint": "What systems did you change afterward?",
        }
    ],
    "technical": [
        {
            "kind": "technical",
            "prompt": "Walk me through a technical decision from your resume and defend the trade-offs.",
            "competency": "engineering-judgment",
            "follow_up_hint": "What would you change at 10x scale?",
        }
    ],
    "resume_defence": [
        {
            "kind": "resume_defence",
            "prompt": "Pick the strongest claim on your resume and defend the metric, ownership, and failure modes.",
            "competency": "ownership",
            "follow_up_hint": "Which parts did you personally implement?",
        }
    ],
    "system_design": TOPIC_QUESTIONS["requirements"],
    "case": TOPIC_QUESTIONS["structure"] + TOPIC_QUESTIONS["prioritization"],
}


class PackQuestion(BaseModel):
    kind: str = "technical"
    prompt: str
    competency: str = "general"
    follow_up_hint: str = ""
    round: str = ""
    time_limit_seconds: int = 0  # 0 = use the pack/kind default


class PackPolicy(BaseModel):
    max_followups: int = 2
    allow_hints: bool = True
    allow_hints_in_mock: bool = False
    time_limit_seconds: int = 0  # soft per-answer budget; 0 = default by question kind


class PackMeta(BaseModel):
    id: str
    version: str = "1.0.0"
    name: str
    description: str = ""
    role: str = "general"
    experience: str = "entry-to-mid"
    duration_minutes: int = 30
    interview: dict[str, Any] = Field(default_factory=dict)
    modes: list[str] = Field(default_factory=lambda: ["learn", "drill", "mock"])
    policy: PackPolicy = Field(default_factory=PackPolicy)
    evaluation: dict[str, Any] = Field(default_factory=dict)
    questions: list[PackQuestion] = Field(default_factory=list)
    warmup: list[PackQuestion] = Field(default_factory=list)
    closing: list[PackQuestion] = Field(default_factory=list)
    rounds: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    allow_custom_role: bool = False
    license: str = "CC-BY-4.0"
    source: str = "folder"


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise ValueError(f"Invalid pack file: {path}")
    return data


def _questions_from_catalog(item: dict[str, Any]) -> list[PackQuestion]:
    out: list[PackQuestion] = []
    # Topic-specific questions first, so they win over generic round defaults.
    for topic in item.get("topics") or []:
        for q in TOPIC_QUESTIONS.get(topic, []):
            kind_round = q["kind"] if q["kind"] in (item.get("rounds") or []) else "technical"
            out.append(PackQuestion(**q, round=kind_round))
    for round_name in item.get("rounds") or ["technical"]:
        for q in ROUND_DEFAULTS.get(round_name, ROUND_DEFAULTS["technical"]):
            out.append(PackQuestion(**q, round=round_name))
    # Deduplicate prompts
    seen: set[str] = set()
    unique: list[PackQuestion] = []
    for q in out:
        if q.prompt in seen:
            continue
        seen.add(q.prompt)
        unique.append(q)
    return unique


def _from_folder() -> list[PackMeta]:
    packs: list[PackMeta] = []
    if not PACKS_DIR.exists():
        return packs
    for child in sorted(PACKS_DIR.iterdir()):
        if not child.is_dir():
            continue
        path = child / "pack.yaml"
        if not path.exists():
            continue
        data = _load_yaml(path)
        packs.append(PackMeta.model_validate({**data, "source": "folder"}))
    return packs


def _from_catalog() -> list[PackMeta]:
    catalog_path = PACKS_DIR / "catalog.yaml"
    if not catalog_path.exists():
        return []
    data = _load_yaml(catalog_path)
    packs: list[PackMeta] = []
    for item in data.get("packs") or []:
        questions = _questions_from_catalog(item)
        packs.append(
            PackMeta(
                id=str(item["id"]),
                name=str(item.get("name") or item["id"]),
                description=str(item.get("description") or ""),
                role=str(item.get("role") or "general"),
                experience=str(item.get("experience") or "any"),
                duration_minutes=int(item.get("duration_minutes") or 40),
                rounds=[str(r) for r in (item.get("rounds") or [])],
                topics=[str(t) for t in (item.get("topics") or [])],
                allow_custom_role=bool(item.get("allow_custom_role")),
                questions=questions,
                warmup=[
                    PackQuestion(
                        kind="hr",
                        prompt="Give a brief introduction tailored to this role.",
                        competency="communication",
                        follow_up_hint="Why this role now?",
                        round="hr",
                    )
                ],
                closing=[
                    PackQuestion(
                        kind="closing",
                        prompt="What questions do you have for the interview panel?",
                        competency="curiosity",
                        follow_up_hint="Ask something specific to the team or product.",
                        round="hr",
                    )
                ],
                source="catalog",
            )
        )
    return packs


@lru_cache
def list_packs() -> list[PackMeta]:
    by_id: dict[str, PackMeta] = {}
    for pack in _from_folder() + _from_catalog():
        by_id[pack.id] = pack
    return sorted(by_id.values(), key=lambda p: p.name.lower())


def get_pack(pack_id: str) -> PackMeta:
    for pack in list_packs():
        if pack.id == pack_id:
            return pack
    raise KeyError(f"Unknown interview pack: {pack_id}")


def planned_questions(pack: PackMeta, count: int) -> list[PackQuestion]:
    bank: list[PackQuestion] = []
    bank.extend(pack.warmup)
    bank.extend(pack.questions)
    bank.extend(pack.closing)
    if not bank:
        return []
    selected = (bank * ((count // len(bank)) + 1))[:count]
    return selected


ROLE_PRESETS: list[dict[str, str]] = [
    {"id": "software-engineer", "label": "Software Engineer"},
    {"id": "backend-engineer", "label": "Backend Engineer"},
    {"id": "frontend-engineer", "label": "Frontend Engineer"},
    {"id": "fullstack-engineer", "label": "Full-Stack Engineer"},
    {"id": "ai-engineer", "label": "AI Engineer"},
    {"id": "ml-engineer", "label": "ML Engineer"},
    {"id": "data-scientist", "label": "Data Scientist"},
    {"id": "data-analyst", "label": "Data Analyst"},
    {"id": "data-engineer", "label": "Data Engineer"},
    {"id": "devops-engineer", "label": "DevOps / SRE"},
    {"id": "security-engineer", "label": "Security Engineer"},
    {"id": "cloud-engineer", "label": "Cloud Engineer"},
    {"id": "mobile-engineer", "label": "Mobile Engineer"},
    {"id": "sdet", "label": "QA / SDET"},
    {"id": "product-manager", "label": "Product Manager"},
    {"id": "product-designer", "label": "Product Designer"},
    {"id": "consultant", "label": "Consultant"},
    {"id": "solutions-engineer", "label": "Solutions Engineer"},
    {"id": "embedded-engineer", "label": "Embedded Engineer"},
    {"id": "research-scientist", "label": "Research Scientist"},
    {"id": "campus-candidate", "label": "Campus / Fresher"},
    {"id": "other", "label": "Other (write your own)"},
]
