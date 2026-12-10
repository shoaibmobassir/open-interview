"""Job-description → interview prep roadmap (heuristic + optional LLM)."""

from __future__ import annotations

import re
from typing import Any

from app.config import Settings
from app.services.model_catalog import ROLE_TO_PACK
from app.services.packs import ROLE_PRESETS, get_pack, list_packs
from app.services.providers.llm_router import LlmProvider, LlmRole, chat_json

# Keyword signals → role preset ids (ordered by specificity).
_ROLE_SIGNALS: list[tuple[str, list[str]]] = [
    ("ai-engineer", [r"\bai engineer\b", r"\bgenai\b", r"\bllm\b", r"\brag\b", r"\blangchain\b", r"\bagents?\b"]),
    ("ml-engineer", [r"\bml engineer\b", r"\bmachine learning\b", r"\bmodel serving\b", r"\bfeature store\b"]),
    ("data-scientist", [r"\bdata scientist\b", r"\bexperimentation\b", r"\bcausal inference\b"]),
    ("data-analyst", [r"\bdata analyst\b", r"\btableau\b", r"\bpower bi\b", r"\bkpi\b"]),
    ("data-engineer", [r"\bdata engineer\b", r"\betl\b", r"\bspark\b", r"\bairflow\b", r"\bwarehouse\b"]),
    ("frontend-engineer", [r"\bfrontend\b", r"\breact\b", r"\btypescript\b", r"\bcss\b", r"\bnext\.?js\b"]),
    ("fullstack-engineer", [r"\bfull[- ]?stack\b"]),
    ("devops-engineer", [r"\bdevops\b", r"\bsre\b", r"\bkubernetes\b", r"\bci/?cd\b", r"\bterraform\b"]),
    ("security-engineer", [r"\bsecurity engineer\b", r"\bappsec\b", r"\bthreat model\b", r"\bpentest\b"]),
    ("cloud-engineer", [r"\bcloud engineer\b", r"\baws\b", r"\bazure\b", r"\bgcp\b"]),
    ("mobile-engineer", [r"\bmobile\b", r"\bios\b", r"\bandroid\b", r"\bswift\b", r"\bkotlin\b"]),
    ("sdet", [r"\bsdet\b", r"\bqa engineer\b", r"\btest automation\b"]),
    ("product-manager", [r"\bproduct manager\b", r"\bpm\b", r"\bproduct sense\b"]),
    ("product-designer", [r"\bproduct designer\b", r"\bux\b", r"\bfigma\b"]),
    ("consultant", [r"\bconsultant\b", r"\bcase interview\b"]),
    ("solutions-engineer", [r"\bsolutions engineer\b", r"\bpre[- ]?sales\b", r"\bsales engineer\b"]),
    ("embedded-engineer", [r"\bembedded\b", r"\bfirmware\b", r"\brtos\b"]),
    ("research-scientist", [r"\bresearch scientist\b", r"\bapplied scientist\b", r"\bphd\b"]),
    ("backend-engineer", [r"\bbackend\b", r"\bapi\b", r"\bmicroservices\b", r"\bjava\b", r"\bgolang\b", r"\bpython\b"]),
    ("software-engineer", [r"\bsoftware engineer\b", r"\bswe\b", r"\bdeveloper\b"]),
    ("campus-candidate", [r"\bfresher\b", r"\bcampus\b", r"\bnew grad\b", r"\bintern\b", r"\bentry[- ]level\b"]),
]

_TOPIC_SIGNALS: list[tuple[str, list[str], str]] = [
    ("System design", [r"\bscale\b", r"\bdistributed\b", r"\bsystem design\b", r"\barchitecture\b"], "high"),
    ("Algorithms / DSA", [r"\bdsa\b", r"\balgorithm\b", r"\bleetcode\b", r"\bdata structures?\b", r"\bcoding\b"], "high"),
    ("LLMs & RAG", [r"\bllm\b", r"\brag\b", r"\bprompt\b", r"\bembedding\b", r"\bvector\b"], "high"),
    ("MLOps / serving", [r"\bmlops\b", r"\bmodel serving\b", r"\bmonitoring\b", r"\bdrift\b"], "medium"),
    ("SQL & analytics", [r"\bsql\b", r"\banalytics\b", r"\bdashboard\b", r"\bwarehouse\b"], "high"),
    ("APIs & backend", [r"\brest\b", r"\bgraphql\b", r"\bapi\b", r"\bmicroservice\b"], "high"),
    ("Frontend craft", [r"\breact\b", r"\baccessibility\b", r"\ba11y\b", r"\bperformance\b", r"\bcss\b"], "medium"),
    ("Cloud & infra", [r"\baws\b", r"\bkubernetes\b", r"\bterraform\b", r"\bci/?cd\b"], "medium"),
    ("Security", [r"\bsecurity\b", r"\boauth\b", r"\bthreat\b", r"\bencryption\b"], "medium"),
    ("Behavioral / ownership", [r"\bcollaborat\b", r"\bownership\b", r"\bstakeholder\b", r"\bleadership\b"], "high"),
    ("Product sense", [r"\bproduct\b", r"\bprioriti[sz]e\b", r"\bmetrics\b", r"\broadmap\b"], "medium"),
    ("Resume defence", [r"\bexperience\b", r"\bproject\b", r"\bimpact\b", r"\bowned\b"], "high"),
]

_QUESTION_BANK: dict[str, list[str]] = {
    "hr": [
        "Walk me through your background for this role in ~2 minutes.",
        "Why this company and this team — what specifically in the JD resonates?",
        "What do you want to learn in the first six months here?",
    ],
    "behavioral": [
        "Tell me about a conflict with a teammate and how you resolved it.",
        "Describe a time you owned a mistake and recovered trust.",
        "Give an example of shipping under ambiguous requirements.",
    ],
    "technical": [
        "Defend a technical decision from your resume — trade-offs and what you would change at 10× scale.",
        "How would you approach an unfamiliar problem out loud before coding?",
        "Walk through how you debug a production incident end to end.",
    ],
    "system_design": [
        "Design a URL shortener — requirements, APIs, data model, bottlenecks.",
        "How would you design a notification system with retries and idempotency?",
        "Where would you put caches, and what consistency model would you choose?",
    ],
    "resume_defence": [
        "Pick your strongest resume metric and defend ownership, baseline, and failure modes.",
        "Which parts of that project did you personally implement?",
        "What would break if traffic increased 10× overnight?",
    ],
    "case": [
        "A consumer app's retention dropped 15% MoM — structure the investigation.",
        "You have three features and one engineer for a quarter. How do you prioritize?",
    ],
    "ai": [
        "When would you fine-tune versus use RAG for a domain Q&A product?",
        "How do you reduce hallucinations in a production LLM feature?",
        "Design offline + online evaluation for an AI feature.",
    ],
}


def _score_role(text: str) -> tuple[str, float]:
    best_id = "software-engineer"
    best = 0
    for role_id, patterns in _ROLE_SIGNALS:
        hits = sum(1 for p in patterns if re.search(p, text, re.I))
        if hits > best:
            best = hits
            best_id = role_id
    confidence = min(0.95, 0.35 + 0.15 * best) if best else 0.4
    return best_id, confidence


def _detect_topics(text: str) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    for name, patterns, priority in _TOPIC_SIGNALS:
        if any(re.search(p, text, re.I) for p in patterns):
            found.append({"name": name, "priority": priority, "why": f"JD signals match {name.lower()}."})
    if not found:
        found = [
            {"name": "Resume defence", "priority": "high", "why": "Every interview probes ownership of your claims."},
            {"name": "Behavioral / ownership", "priority": "high", "why": "STAR stories are almost always asked."},
            {"name": "Role fundamentals", "priority": "high", "why": "Cover the core stack named in the JD."},
        ]
    # Always include resume defence & behavioral if missing
    names = {t["name"] for t in found}
    if "Resume defence" not in names:
        found.append({"name": "Resume defence", "priority": "high", "why": "Expect deep dives on your projects."})
    if "Behavioral / ownership" not in names:
        found.append(
            {"name": "Behavioral / ownership", "priority": "medium", "why": "Collaboration and ownership stories."}
        )
    return found


_SKILL_PATTERNS: list[tuple[str, str]] = [
    ("Python", r"\bpython\b"),
    ("TypeScript / JS", r"\b(typescript|javascript|node\.?js)\b"),
    ("React", r"\breact\b"),
    ("Go", r"\bgolang\b|\bgo(?:lang)?\b(?!\s*to\b)"),
    ("Java", r"\bjava\b"),
    ("SQL", r"\bsql\b"),
    ("AWS", r"\baws\b"),
    ("Kubernetes", r"\bkubernetes\b|\bk8s\b"),
    ("Docker", r"\bdocker\b"),
    ("RAG / LLMs", r"\b(rag|llm|genai|langchain|llamaindex)\b"),
    ("PyTorch / TF", r"\b(pytorch|tensorflow)\b"),
    ("System design", r"\b(system design|distributed|scalability)\b"),
    ("REST / APIs", r"\b(rest|graphql|api)\b"),
    ("Spark", r"\bspark\b"),
    ("Airflow", r"\bairflow\b"),
    ("Security / AppSec", r"\b(appsec|oauth|threat model|security)\b"),
    ("Figma / UX", r"\b(figma|ux research)\b"),
]


def _extract_skills(text: str) -> dict[str, list[str]]:
    """Split JD into must-have vs nice-to-have skill chips."""
    must_section = ""
    nice_section = ""
    # Prefer requirements / qualifications blocks when present
    req = re.search(
        r"(required|requirements|must[- ]have|minimum qualifications)([\s\S]{0,1800}?)(nice|preferred|bonus|plus|responsibilities|$)",
        text,
        re.I,
    )
    if req:
        must_section = req.group(2)
    pref = re.search(
        r"(nice[- ]to[- ]have|preferred|bonus|good to have|plus)([\s\S]{0,1200}?)(responsibilities|about |benefits|$)",
        text,
        re.I,
    )
    if pref:
        nice_section = pref.group(2)

    scan_must = must_section or text
    scan_nice = nice_section or ""
    must: list[str] = []
    nice: list[str] = []
    for label, pat in _SKILL_PATTERNS:
        if re.search(pat, scan_must, re.I):
            must.append(label)
        elif scan_nice and re.search(pat, scan_nice, re.I):
            nice.append(label)
    # If everything landed only via full-text, keep top signals as must
    if not must:
        for label, pat in _SKILL_PATTERNS:
            if re.search(pat, text, re.I):
                must.append(label)
            if len(must) >= 8:
                break
    return {"must_haves": must[:10], "nice_to_haves": nice[:8]}


def _guess_company_name(text: str) -> str:
    patterns = [
        r"(?:^|\n)\s*about\s+([A-Z][A-Za-z0-9&.\- ]{1,40}?)(?:\n|$)",
        r"(?:at|join)\s+([A-Z][A-Za-z0-9&.\-]{1,40})\b",
        r"^([A-Z][A-Za-z0-9&.\-]{1,40})\s+is\s+(?:hiring|looking)",
    ]
    for pat in patterns:
        m = re.search(pat, text.strip(), re.I | re.M)
        if m:
            name = m.group(1).strip(" .,")
            # Prefer first two tokens for names like "Acme AI"
            parts = name.split()
            if len(parts) > 3:
                name = " ".join(parts[:3])
            if name.lower() not in {"we", "the", "our", "this", "job", "role", "team"}:
                return name
    return ""


def _interview_format(role_id: str, topics: list[dict[str, str]], text: str) -> list[dict[str, str]]:
    """Likely loop based on role + JD wording."""
    rounds = [
        {"round": "Recruiter / HR screen", "focus": "Motivation, logistics, high-level fit", "tip": "90s intro mapped to JD must-haves."},
        {"round": "Hiring manager", "focus": "Resume defence + role judgment", "tip": "Defend metrics and ownership on your strongest project."},
    ]
    names = " ".join(t["name"].lower() for t in topics)
    if "algorithm" in names or role_id in {"software-engineer", "backend-engineer", "campus-candidate", "fullstack-engineer"}:
        rounds.append(
            {"round": "Coding / DSA", "focus": "Think-aloud problem solving", "tip": "Clarify → Approach → Complexity → Edge cases."}
        )
    if "system design" in names or re.search(r"architect|scale|distributed", text, re.I):
        rounds.append(
            {"round": "System design", "focus": "Requirements, APIs, data, trade-offs", "tip": "State assumptions early; compare 2 designs."}
        )
    if role_id in {"ai-engineer", "ml-engineer", "research-scientist"} or "llm" in names:
        rounds.append(
            {"round": "AI / ML deep dive", "focus": "RAG, eval, latency, failure modes", "tip": "Bring one production-shaped example end to end."}
        )
    if role_id in {"product-manager", "consultant"}:
        rounds.append(
            {"round": "Case / product sense", "focus": "Structure, metrics, recommendation", "tip": "Structure first; quantify second."}
        )
    rounds.append(
        {"round": "Behavioral / values", "focus": "STAR stories and collaboration", "tip": "Prepare conflict, failure, ownership, ambiguity."}
    )
    if re.search(r"onsite|panel|loop", text, re.I):
        rounds.append(
            {"round": "Panel / onsite", "focus": "Cross-functional fit", "tip": "Ask sharp questions about team success metrics."}
        )
    return rounds


def _company_profile(text: str) -> dict[str, Any]:
    lower = text.lower()
    stage = "unknown"
    if any(w in lower for w in ("series a", "series b", "startup", "early-stage", "seed")):
        stage = "startup / growth"
    elif any(w in lower for w in ("enterprise", "fortune", "global", "multinational", "faang", "big tech")):
        stage = "large / enterprise"
    elif any(w in lower for w in ("mid-size", "scale-up", "series c", "series d")):
        stage = "scale-up"

    culture: list[str] = []
    if re.search(r"fast[- ]paced|ambiguity|wear many hats", text, re.I):
        culture.append("Ambiguity and ownership expected")
    if re.search(r"collaborat|cross[- ]functional|stakeholder", text, re.I):
        culture.append("Cross-functional collaboration")
    if re.search(r"customer|client[- ]facing|user[- ]centric", text, re.I):
        culture.append("Customer / user oriented")
    if re.search(r"research|publication|paper", text, re.I):
        culture.append("Research-minded")
    if re.search(r"remote|hybrid|work from home", text, re.I):
        culture.append("Remote / hybrid friendly")
    if not culture:
        culture.append("Standard professional interview bar")

    domain = "general tech"
    for label, pat in [
        ("AI / ML product", r"\b(ai|ml|llm|genai)\b"),
        ("Fintech", r"\b(fintech|payments?|banking|trading)\b"),
        ("Health / biotech", r"\b(health|clinic|biotech|pharma)\b"),
        ("Developer tools", r"\b(developer tools|devtools|sdk|platform)\b"),
        ("E-commerce", r"\b(e-?commerce|retail|marketplace)\b"),
        ("Infrastructure", r"\b(infra|cloud|devops|platform eng)\b"),
        ("Edtech", r"\b(edtech|education|learning)\b"),
        ("Legaltech", r"\b(legaltech|law firm|legal)\b"),
    ]:
        if re.search(pat, text, re.I):
            domain = label
            break

    name = _guess_company_name(text)
    skills = _extract_skills(text)
    return {
        "name": name,
        "stage": stage,
        "domain": domain,
        "culture_signals": culture,
        "must_haves": skills["must_haves"],
        "nice_to_haves": skills["nice_to_haves"],
    }


def _question_types(role_id: str, topics: list[dict[str, str]], text: str) -> list[dict[str, Any]]:
    types: list[dict[str, Any]] = [
        {
            "type": "HR / intro",
            "likelihood": "almost always",
            "examples": _QUESTION_BANK["hr"],
            "how_to_prep": "Write a 90-second narrative tied to this JD's top 3 requirements.",
        },
        {
            "type": "Behavioral (STAR)",
            "likelihood": "very likely",
            "examples": _QUESTION_BANK["behavioral"],
            "how_to_prep": "Prepare 4 stories: conflict, failure, ownership, ambiguity.",
        },
        {
            "type": "Resume defence",
            "likelihood": "very likely",
            "examples": _QUESTION_BANK["resume_defence"],
            "how_to_prep": "For every metric on your resume, know baseline, method, and your exact ownership.",
        },
    ]
    topic_names = " ".join(t["name"].lower() for t in topics)
    if "system design" in topic_names or re.search(r"architect|scale", text, re.I):
        types.append(
            {
                "type": "System design",
                "likelihood": "likely",
                "examples": _QUESTION_BANK["system_design"],
                "how_to_prep": "Practice clarifying requirements → API → data → bottlenecks → trade-offs.",
            }
        )
    if "algorithm" in topic_names or role_id in {"software-engineer", "backend-engineer", "campus-candidate"}:
        types.append(
            {
                "type": "Coding / DSA think-aloud",
                "likelihood": "likely",
                "examples": _QUESTION_BANK["technical"][:2],
                "how_to_prep": "Narrate Clarify → Approach → Complexity → Edge cases before coding.",
            }
        )
    if "llm" in topic_names or role_id in {"ai-engineer", "ml-engineer", "research-scientist"}:
        types.append(
            {
                "type": "AI / ML deep dive",
                "likelihood": "very likely",
                "examples": _QUESTION_BANK["ai"],
                "how_to_prep": "Be ready on RAG vs fine-tune, eval plans, latency, and failure modes.",
            }
        )
    if role_id in {"consultant", "product-manager"}:
        types.append(
            {
                "type": "Case / product sense",
                "likelihood": "very likely",
                "examples": _QUESTION_BANK["case"],
                "how_to_prep": "Structure first, quantify second, recommend with trade-offs.",
            }
        )
    types.append(
        {
            "type": "Role fundamentals",
            "likelihood": "almost always",
            "examples": _QUESTION_BANK["technical"],
            "how_to_prep": "Map JD must-haves to 5 talking points with evidence from your work.",
        }
    )
    return types


def _roadmap(topics: list[dict[str, str]], role_label: str) -> list[dict[str, Any]]:
    high = [t["name"] for t in topics if t["priority"] == "high"]
    medium = [t["name"] for t in topics if t["priority"] != "high"]
    return [
        {
            "day_range": "Days 1–2",
            "focus": "JD decode + resume defence",
            "actions": [
                f"Highlight must-have skills for {role_label} and mark gaps honestly.",
                "Rewrite your intro so every sentence maps to a JD requirement.",
                "For each resume bullet, write: metric, baseline, your ownership, failure mode.",
            ],
        },
        {
            "day_range": "Days 3–5",
            "focus": "Core topics",
            "actions": [
                f"Deep practice on: {', '.join(high[:4]) or 'role fundamentals'}.",
                "Do 2 timed think-aloud drills (15 min each) without notes.",
                "Draft 4 STAR stories (conflict, failure, ownership, ambiguity).",
            ],
        },
        {
            "day_range": "Days 6–8",
            "focus": "Pressure + breadth",
            "actions": [
                f"Cover secondary topics: {', '.join(medium[:3]) or 'system design or coding'}." if medium else "Run a system design or coding mock.",
                "Run one OpenInterview Learn mode, then one Mock mode (no hints).",
                "Collect quotes from feedback and turn gaps into drills.",
            ],
        },
        {
            "day_range": "Days 9–10",
            "focus": "Polish & company fit",
            "actions": [
                "Practice 'Why this company?' with specifics from the JD/product.",
                "Do a full Mock interview matching the suggested pack.",
                "Prepare 3 sharp questions for the panel (team, roadmap, success metrics).",
            ],
        },
    ]


def _heuristic_roadmap(jd: str, role_hint: str = "", level: str = "mid") -> dict[str, Any]:
    text = f"{role_hint}\n{jd}".strip()
    role_id, confidence = _score_role(text)
    if role_hint:
        hint = role_hint.strip().lower().replace(" ", "-")
        for preset in ROLE_PRESETS:
            if preset["id"] == hint or preset["label"].lower() == role_hint.strip().lower():
                role_id = preset["id"]
                confidence = max(confidence, 0.7)
                break

    role_label = next((r["label"] for r in ROLE_PRESETS if r["id"] == role_id), "Software Engineer")
    pack_id = ROLE_TO_PACK.get(role_id, "custom-other")
    try:
        pack = get_pack(pack_id)
        pack_name = pack.name
        pack_rounds = pack.rounds
    except KeyError:
        pack_name = pack_id
        pack_rounds = ["hr", "technical", "behavioral"]

    topics = _detect_topics(text)
    company = _company_profile(text)
    question_types = _question_types(role_id, topics, text)
    interview_format = _interview_format(role_id, topics, text)

    also_ask = [
        "How does this team measure success for someone in this role after 90 days?",
        "What is the hardest technical/product problem the team is solving right now?",
        "How do interviews here weight coding vs system design vs resume depth?",
        "What does a strong first project look like for this hire?",
    ]
    if company["domain"] != "general tech":
        also_ask.insert(
            0,
            f"What domain constraints in {company['domain']} change how you evaluate candidates?",
        )
    if company.get("name"):
        also_ask.append(f"Why {company['name']} specifically — what about their product or stage fits you?")

    high_topics = [t["name"] for t in topics if t["priority"] == "high"][:3]
    checklist = [
        "Highlight JD must-haves and mark personal gaps",
        "Rewrite 90-second intro tied to top 3 requirements",
        "Resume defence cards for every metric (baseline / ownership / failure)",
        "4 STAR stories ready (conflict, failure, ownership, ambiguity)",
        f"Deep practice: {', '.join(high_topics) or 'role fundamentals'}",
        "One Learn-mode mock, then one no-hints Mock",
        "3 sharp questions prepared for the panel",
    ]

    available_packs = [
        {"id": p.id, "name": p.name, "why": "Matches detected role signals"}
        for p in list_packs()
        if p.id == pack_id
    ]
    # Suggest shared companions
    for sid, why in [
        ("resume-defence", "Sharpen ownership answers before the main mock"),
        ("behavioral-star", "STAR fluency for HR / behavioral rounds"),
        ("system-design", "If the JD stresses scale or architecture"),
    ]:
        if sid != pack_id:
            try:
                p = get_pack(sid)
                available_packs.append({"id": p.id, "name": p.name, "why": why})
            except KeyError:
                continue

    company_bit = company["name"] or company["domain"]
    article = "an" if role_label[:1].lower() in "aeiou" else "a"
    return {
        "source": "heuristic",
        "company_profile": company,
        "detected_role": {
            "id": role_id,
            "label": role_label,
            "confidence": round(confidence, 2),
            "level_hint": level,
        },
        "suggested_pack": {
            "id": pack_id,
            "name": pack_name,
            "rounds": pack_rounds,
        },
        "topics": topics,
        "question_types": question_types,
        "interview_format": interview_format,
        "checklist": checklist,
        "roadmap": _roadmap(topics, role_label),
        "also_ask": also_ask,
        "suggested_packs": available_packs[:5],
        "summary": (
            f"This JD reads like {article} {role_label} loop"
            f"{f' at {company_bit}' if company_bit else ''} with emphasis on "
            f"{', '.join(t['name'] for t in topics[:3])}. "
            f"Profile: {company['domain']} ({company['stage']}). "
            f"Start with the {pack_name} pack, then add resume defence drills."
        ),
    }


def _merge_llm(base: dict[str, Any], llm: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    out["source"] = "llm+heuristic"
    if isinstance(llm.get("summary"), str) and llm["summary"].strip():
        out["summary"] = llm["summary"].strip()
    if isinstance(llm.get("topics"), list) and llm["topics"]:
        merged = []
        for item in llm["topics"][:10]:
            if isinstance(item, dict) and item.get("name"):
                merged.append(
                    {
                        "name": str(item["name"]),
                        "priority": str(item.get("priority") or "medium"),
                        "why": str(item.get("why") or ""),
                    }
                )
        if merged:
            out["topics"] = merged
    if isinstance(llm.get("question_types"), list) and llm["question_types"]:
        cleaned = []
        for item in llm["question_types"][:8]:
            if not isinstance(item, dict):
                continue
            cleaned.append(
                {
                    "type": str(item.get("type") or "Question"),
                    "likelihood": str(item.get("likelihood") or "likely"),
                    "examples": [str(x) for x in (item.get("examples") or [])][:4],
                    "how_to_prep": str(item.get("how_to_prep") or ""),
                }
            )
        if cleaned:
            out["question_types"] = cleaned
    if isinstance(llm.get("roadmap"), list) and llm["roadmap"]:
        road = []
        for item in llm["roadmap"][:6]:
            if not isinstance(item, dict):
                continue
            road.append(
                {
                    "day_range": str(item.get("day_range") or item.get("phase") or "Phase"),
                    "focus": str(item.get("focus") or ""),
                    "actions": [str(a) for a in (item.get("actions") or [])][:5],
                }
            )
        if road:
            out["roadmap"] = road
    if isinstance(llm.get("also_ask"), list) and llm["also_ask"]:
        out["also_ask"] = [str(x) for x in llm["also_ask"][:6]]
    if isinstance(llm.get("company_profile"), dict):
        cp = llm["company_profile"]
        base_cp = out["company_profile"]
        out["company_profile"] = {
            "name": str(cp.get("name") or base_cp.get("name") or ""),
            "stage": str(cp.get("stage") or base_cp["stage"]),
            "domain": str(cp.get("domain") or base_cp["domain"]),
            "culture_signals": [str(x) for x in (cp.get("culture_signals") or base_cp["culture_signals"])][:6],
            "must_haves": [str(x) for x in (cp.get("must_haves") or base_cp.get("must_haves") or [])][:10],
            "nice_to_haves": [str(x) for x in (cp.get("nice_to_haves") or base_cp.get("nice_to_haves") or [])][:8],
        }
    if isinstance(llm.get("interview_format"), list) and llm["interview_format"]:
        fmt = []
        for item in llm["interview_format"][:8]:
            if not isinstance(item, dict):
                continue
            fmt.append(
                {
                    "round": str(item.get("round") or "Round"),
                    "focus": str(item.get("focus") or ""),
                    "tip": str(item.get("tip") or ""),
                }
            )
        if fmt:
            out["interview_format"] = fmt
    if isinstance(llm.get("checklist"), list) and llm["checklist"]:
        out["checklist"] = [str(x) for x in llm["checklist"][:10]]
    return out


def analyze_job_description(
    settings: Settings,
    *,
    job_description: str,
    role_hint: str = "",
    level: str = "mid",
    llm_provider: LlmProvider = LlmProvider.mock,
    llm_model: str = "",
) -> dict[str, Any]:
    jd = job_description.strip()
    if len(jd) < 40:
        raise ValueError("Paste a fuller job description (at least a few sentences).")

    base = _heuristic_roadmap(jd, role_hint=role_hint, level=level)

    if llm_provider == LlmProvider.mock:
        return base

    prompt = {
        "role": "system",
        "content": (
            "You are an interview coach. Analyze a job description and return ONLY JSON with keys: "
            "summary (string), "
            "company_profile {name, stage, domain, culture_signals[], must_haves[], nice_to_haves[]}, "
            "topics [{name, priority, why}], "
            "question_types [{type, likelihood, examples[], how_to_prep}], "
            "interview_format [{round, focus, tip}], "
            "checklist [string], "
            "roadmap [{day_range, focus, actions[]}], also_ask [string]. "
            "Tailor everything to this company's domain and stage. "
            "No leaked proprietary company interview questions — original practice prompts only."
        ),
    }
    user = {
        "role": "user",
        "content": (
            f"Target level: {level}\nRole hint: {role_hint or 'infer'}\n"
            f"Heuristic guess: {base['detected_role']['label']} / pack {base['suggested_pack']['id']}\n\n"
            f"JOB DESCRIPTION:\n{jd[:8000]}"
        ),
    }
    llm = chat_json(
        settings,
        provider=llm_provider,
        role=LlmRole.evaluator,
        messages=[prompt, user],
        model_override=llm_model or None,
        temperature=0.3,
    )
    if not llm:
        base["source"] = "heuristic (llm unavailable)"
        return base
    return _merge_llm(base, llm)
